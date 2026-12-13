"""Static evaluation figures using the project's pinned Pillow dependency."""
from PIL import Image, ImageDraw, ImageFont
from sklearn.metrics import precision_recall_curve, roc_curve

INK = "#172d48"
BLUE = "#275bcc"
TEAL = "#007969"
ORANGE = "#b34a23"
NAMES = {"baseline": "Majority baseline", "logistic_regression": "Logistic regression",
         "model": "Random forest"}


def canvas(width, height, title):
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)

    def label(x, y, value, size=19, color=INK, anchor="lm"):
        draw.text((x, y), str(value), fill=color, font=ImageFont.load_default(size=size),
                  anchor=anchor)

    label(36, 38, title, 30)
    return image, draw, label


def comparison_plots(folder, rows, actual, scores):
    image, draw, label = canvas(1200, 720, "Fixed test set   /   Attack is the positive class")
    label(36, 84, "Rows: actual normal, attack      Columns: predicted normal, attack")
    for i, row in enumerate(rows):
        x = 36 + i * 390
        label(x, 142, NAMES[row["model"]], 23)
        for j, count in enumerate(sum(row["matrix"], [])):
            left, top = x + j % 2 * 165, 175 + j // 2 * 85
            fraction = count / max(1, sum(row["matrix"][j // 2]))
            color = TEAL if j in (0, 3) else ORANGE
            shade = Image.blend(Image.new("RGB", (1, 1), "white"),
                                Image.new("RGB", (1, 1), color), .1 + .9 * fraction)
            draw.rectangle((left, top, left + 161, top + 81), shade.getpixel((0, 0)))
            label(left + 81, top + 41, count, 27, "white" if fraction > .55 else INK, "mm")
        for k, key in enumerate(["accuracy", "precision", "recall", "f1"]):
            y = 390 + k * 74
            label(x, y, key.upper())
            if key == "precision" and row["precision_undefined"]:
                label(x + 325, y, "Undefined", anchor="rm")
                continue
            label(x + 325, y, f'{row[key]:.2%}', anchor="rm")
            draw.line((x, y + 24, x + 325, y + 24), "#e3ebf4", 10)
            if row[key]:
                draw.line((x, y + 24, x + 325 * row[key], y + 24), BLUE, 10)
    label(36, 683, "Cell shading shows the fraction within each actual class. Bars run from 0 to 100%.", 17)
    image.save(folder / "model_comparison.png")

    image, draw, label = canvas(1200, 720, "Ranking performance   /   Fixed test set")
    for panel, title in enumerate(["ROC   /   True positive rate", "Precision-recall   /   Precision"]):
        x = 80 + 590 * panel
        label(x, 96, title, 23)
        for tick in range(6):
            a, b = x + 92 * tick, 530 - 80 * tick
            draw.line((a, 130, a, 530), "#dce5ed")
            draw.line((x, b, x + 460, b), "#dce5ed")
            label(a, 550, f"{tick/5:.1f}", 16, anchor="mm")
            label(x - 12, b, f"{tick/5:.1f}", 16, anchor="rm")
        label(x + 230, 581, "Recall" if panel else "False positive rate", anchor="mm")
        ref = 530 - 400 * actual.mean()
        draw.line((x, ref, x + 460, ref) if panel else (x, 530, x + 460, 130), "#8998a8", 2)
        for j, (row, color) in enumerate(zip(rows[1:], [ORANGE, BLUE])):
            name = row["model"]
            if panel:
                v, u, _ = precision_recall_curve(actual, scores[name])
                metric = f'AP {row["average_precision"]:.5f}'
            else:
                u, v, _ = roc_curve(actual, scores[name])
                metric = f'AUC {row["roc_auc"]:.5f}'
            draw.line([(x + 460 * a, 530 - 400 * b) for a, b in zip(u, v)], color, 3)
            label(x, 619 + 30*j, NAMES[name] + "    " + metric, 19, color)
    label(80, 691, "Grey references: random ranking (ROC) and attack prevalence (PR).", 17)
    image.save(folder / "ranking_curves.png")


def coefficient_plot(folder, coefficients):
    image, draw, label = canvas(1200, 925, "Logistic regression   /   Standardized coefficients")
    label(36, 86, "Change in attack log-odds per training standard deviation, holding other features fixed.")
    values = coefficients.coefficient
    scale = 300 / max(values.abs().max(), 1e-12)
    draw.line((775, 124, 775, 863), "#9baabb", 2)
    for i, group in enumerate([values[values > 0].nlargest(10), values[values < 0].nsmallest(10)]):
        for j, (index, value) in enumerate(group.items()):
            y = 144 + i * 380 + j * 36
            label(36, y, coefficients.loc[index, "feature"])
            draw.line((775, y, 775 + value * scale, y), ORANGE if value > 0 else TEAL, 17)
            label(1160, y, f"{value:+.3f}", anchor="rm")
    label(36, 890, "Top ten in each direction. Correlated features can share weight. Coefficients do not establish causality.", 17)
    image.save(folder / "logistic_coefficients.png")
