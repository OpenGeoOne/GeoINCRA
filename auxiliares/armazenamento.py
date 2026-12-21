"""Leitor de catálogos GeoOne. Não possui operações de publicação."""

import time, hashlib, json, math, os, re, tempfile
from contextlib import ExitStack
from pathlib import Path, PurePosixPath
from .rede import download, fetch_many, validar_url, quote

DEFAULT = "https://huggingface.co/datasets/GeoOne/incra-brasil/resolve/main"


class Ausente(ValueError):
    pass


MAX_FILES = 300
MAX_BYTES = 512 * 1024**2
META = 20 * 1024**2
WORKERS = 4


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def check(stop):
    if stop():
        raise InterruptedError("Consulta cancelada.")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(path, stop):
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            check(stop)
            b = f.read(1024 * 1024)
            if not b:
                return h.hexdigest()
            h.update(b)


def safe(rel):
    p = PurePosixPath(rel)
    require(
        rel
        and not p.is_absolute()
        and ".." not in p.parts
        and not any(c in rel for c in ":\\?#%"),
        "Caminho inválido no índice.",
    )
    return rel


def atomic(path, fn):
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".part")
    try:
        with os.fdopen(fd, "wb") as f:
            fn(f)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def valid(p, e, stop):
    return (
        p.is_file()
        and p.stat().st_size == e["bytes"]
        and sha(p, stop) == e["sha256"]
    )


def urlfile(root, rel):
    return root + "/" + quote(safe(rel), safe="/")


def metadata(root, remote, rel, stop):
    if remote:
        return download(urlfile(root, rel), META, stop)
    p = Path(root) / safe(rel)
    require(
        p.is_file() and p.stat().st_size <= META,
        "Metadados ausentes ou grandes demais em " + str(p),
    )
    return p.read_bytes()


def prepare(source, box, cache, stop=lambda: False, base="sigef_geo"):
    check(stop)
    root = source.strip().rstrip("/")
    remote = "://" in root
    if not remote:
        p = Path(root).expanduser()
        if p.name == "catalogo.json":
            p = p.parent
        root = str(p.resolve())
    else:
        validar_url(root)
    cache = Path(cache)
    cache.mkdir(exist_ok=True, parents=True)
    rev = ""
    hf = re.fullmatch(
        r"https://huggingface.co/datasets/([\w.-]+/[\w.-]+)/resolve/([\w.-]+)",
        root,
    )
    if hf:
        repo, branch = hf.groups()
        rev = (
            branch
            if re.fullmatch("[a-f0-9]{40}", branch)
            else json.loads(
                download(
                    "https://huggingface.co/api/datasets/"
                    + repo
                    + "/revision/"
                    + branch,
                    META,
                    stop,
                )
            )["sha"]
        )
        require(re.fullmatch("[a-f0-9]{40}", rev), "Revisão inválida.")
        root = "https://huggingface.co/datasets/" + repo + "/resolve/" + rev
    cat = json.loads(metadata(root, remote, "catalogo.json", stop))
    require(
        cat.get("status") == "verificado"
        and cat.get("versao_formato") == "geoone-incra-fgb/1"
        and cat.get("bloco_graus") == 10,
        "Catálogo GeoOne incompatível.",
    )
    ce = next((x for x in cat["camadas"] if x["id"] == base), None)
    if not ce:
        raise Ausente("Camada ausente no catálogo: " + base)
    key = ce["indice_sha256"]
    version = ce.get("versao_camada", cat["versao_dataset"])
    date = ce.get("backup_geoone") or cat.get("gerado_em_utc", version)[:10]
    token = digest(json.dumps([rev or version, key]).encode())
    indexfile = cache / ("indice_" + token + ".json")
    cached = indexfile.is_file() and indexfile.stat().st_size <= META
    raw = indexfile.read_bytes() if cached else b""
    cached = cached and digest(raw) == key
    if not cached:
        raw = metadata(root, remote, ce["indice"], stop)
        require(digest(raw) == key, "Falha no SHA-256 do índice.")
        atomic(indexfile, lambda f: f.write(raw))
    idx = json.loads(raw)
    require(
        idx["camada"] == base
        and idx["passo_graus"] == (0.5 if base == "sigef_geo" else 1)
        and idx["crs"] == "EPSG:4674"
        and idx["ordem_bbox"] == "xmin,ymin,xmax,ymax"
        and idx["versao_formato"] == cat["versao_formato"]
        and len(idx["arquivos"]) == ce["arquivos"]
        and idx["feicoes"] == ce["feicoes"],
        "Índice incompatível com o catálogo.",
    )
    x, y, X, Y = box
    require(
        all(math.isfinite(v) for v in box) and x < X and y < Y,
        "Extensão inválida.",
    )
    items = []
    total = 0
    paths = set()
    for e in idx["arquivos"]:
        l, b, r, t = e["bbox_real"]
        if l > X or r < x or b > Y or t < y:
            continue
        rel = safe(e["arquivo"])
        k = e["sha256"]
        require(
            rel.endswith(".fgb")
            and rel not in paths
            and re.fullmatch("[0-9a-f]{64}", k)
            and e["bytes"] > 0,
            "Entrada inválida ou repetida.",
        )
        paths.add(rel)
        total += e["bytes"]
        items.append((e, cache / (k + ".fgb") if remote else Path(root) / rel))
    blocked = len(items) > MAX_FILES or total > MAX_BYTES
    missing = []
    if remote:
        for i, (e, p) in enumerate(items):
            check(stop)
            if valid(p, e, stop):
                continue
            # O provedor OGR pode manter o arquivo original aberto no Windows.
            choices = sorted(cache.glob(e["sha256"] + "_*.fgb"))
            alt = next((a for a in choices if valid(a, e, stop)), None)
            if alt:
                items[i] = (e, alt)
                continue
            if p.exists():
                p = cache / (e["sha256"] + "_" + str(time.time_ns()) + ".fgb")
                items[i] = (e, p)
            missing.append((e, p))
    else:
        for e, p in items:
            check(stop)
            require(
                p.is_file() and p.stat().st_size == e["bytes"],
                "Arquivo local ausente ou incompleto: " + p.name,
            )
    need = sum(e["bytes"] for e, p in missing)
    label = "Remoto" if remote else "Disco local"
    msg = (
        f"{label}  •  {len(items)} arquivos  •  {total / 1048576:.2f} MiB para leitura\n"
        f"Download FGB: {len(missing)} arquivos ({need / 1048576:.2f} MiB)  •  "
        + (
            f"{len(items) - len(missing)} em cache"
            if remote
            else "sem tráfego de rede"
        )
        + f"\nÍndice: {'cache validado' if cached else 'carregado'}  •  Backup GeoOne: {date}"
    )
    if blocked:
        msg += f"\nLimite de {MAX_FILES} arquivos ou 512 MiB ultrapassado. Reduza a extensão."
    return dict(
        root=root,
        remote=remote,
        items=items,
        missing=missing,
        total=total,
        need=need,
        blocked=blocked,
        message=msg,
        index=idx,
        version=version,
        rev=rev,
        token=token,
        cached=cached,
        date=date,
    )


def materialize(plan, stop=lambda: False, progress=lambda x: None):
    require(not plan["blocked"], plan["message"])
    miss = plan["missing"]
    for offset in range(0, len(miss), WORKERS):
        batch = miss[offset : offset + WORKERS]
        with ExitStack() as cleanup, ExitStack() as files:
            jobs = []
            paths = []
            for e, p in batch:
                stream = files.enter_context(
                    tempfile.NamedTemporaryFile(
                        dir=p.parent, suffix=".part", delete=False
                    )
                )
                tmp = Path(stream.name)
                cleanup.callback(tmp.unlink, missing_ok=True)
                paths.append(tmp)
                jobs.append(
                    (urlfile(plan["root"], e["arquivo"]), e["bytes"], stream)
                )
            results = fetch_many(jobs, stop)
            files.close()
            for (e, p), result, tmp in zip(batch, results, paths):
                check(stop)
                require(
                    result == (e["bytes"], e["sha256"]),
                    "Arquivo corrompido: " + e["arquivo"],
                )
                os.replace(tmp, p)
            progress((offset + len(batch)) * 100 / len(miss))
    for i, (e, p) in enumerate(plan["items"]):
        check(stop)
        if not plan["remote"]:
            require(valid(p, e, stop), "SHA-256 inválido: " + p.name)
            progress((i + 1) * 100 / len(plan["items"]))
    return [p for e, p in plan["items"]]

# SHA-256 do arquivo público BR_UF_2020.fgb exportado do shapefile original.
UF_SHA = "1c4ffcbd7d95c36121370a5700e85fa0b2553e43c4e075a1912695482b098047"  # pragma: allowlist secret
UF_SIZE = 7201280


def limites_uf(cache, feedback):
    stop = feedback.isCanceled
    check(stop)
    folder = Path(cache) / "layers" / UF_SHA
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "BR_UF_2020.fgb"
    expected = {"bytes": UF_SIZE, "sha256": UF_SHA}
    if valid(path, expected, stop):
        feedback.pushInfo("Limites estaduais verificados no cache local.")
        return path

    def write(stream):
        result = download(urlfile(DEFAULT, "layers/" + path.name),
                          UF_SIZE, stop, stream)
        check(stop)
        require(result == (UF_SIZE, UF_SHA),
                "Tamanho ou SHA-256 inválido para os limites estaduais.")

    feedback.pushInfo("Baixando limites estaduais da GeoOne (6,87 MiB).")
    try:
        atomic(path, write)
    except InterruptedError:
        raise
    except (OSError, ValueError) as exc:
        if not valid(path, expected, stop):
            raise ValueError(
                "Não foi possível obter os limites estaduais do Hugging Face. "
                "Verifique a conexão e tente novamente. " + str(exc)
            ) from exc
    return path
