from qgis.core import QgsFillSymbol, QgsRuleBasedRenderer

STATUS = ["CERTIFICADA", "REGISTRADA", "TITULACAO", "APROVACAO_FISCAL"]
LABELS = ["Certificada", "Registrada", "Em titulação", "Aprovação fiscal"]


def aplicar_estilo(layer, sigef):
    root = QgsRuleBasedRenderer.Rule(None)

    def rule(parent, label, expression, rgb, hatch=False):
        symbol = QgsFillSymbol.createSimple(
            {
                "color": rgb + (",105" if hatch else ",38"),
                "style": "b_diagonal" if hatch else "solid",
                "outline_color": rgb + ",215",
                "outline_width": "0.33",
                "outline_style": "solid" if sigef else "dash",
            }
        )
        item = QgsRuleBasedRenderer.Rule(symbol)
        item.setLabel(label)
        item.setFilterExpression(expression)
        parent.appendChild(item)

    if sigef:
        for status, label, rgb in zip(
            STATUS,
            LABELS,
            ["0,134,94", "24,98,196", "192,113,0", "138,64,177"],
        ):
            group = QgsRuleBasedRenderer.Rule(None)
            group.setLabel(label)
            group.setFilterExpression(f"status = '{status}'")
            root.appendChild(group)
            rule(group, "Particular", "natureza = 'Particular'", rgb)
            rule(
                group,
                "Gleba pública ou floresta pública",
                "natureza IN ('Gleba Pública','Floresta Pública')",
                rgb,
                True,
            )
            rule(
                group,
                "Outras naturezas",
                "natureza IS NOT NULL AND natureza NOT IN ('Particular','Gleba Pública','Floresta Pública')",
                "179,74,35",
            )
            rule(
                group, "Natureza não informada", "natureza IS NULL", "95,95,95"
            )
    else:
        rule(root, "Particular", "natureza = 'Particular'", "0,134,94")
        rule(root, "Público", "natureza = 'Público'", "198,82,15", True)
    rule(root, "Não classificado", "ELSE", "95,95,95")
    layer.setRenderer(QgsRuleBasedRenderer(root))
    layer.triggerRepaint()
