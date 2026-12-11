"""Chart builders with one consistent visual style for the dashboard and exported charts."""
import plotly.graph_objects as go

FONT = 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
ACCENT = "#2a78d6"
MUTED = "#c4d6ee"
TEXT = "#1b1f24"
TEXT_SECONDARY = "#5b6270"
GRID = "#eceef1"
BASELINE = "#cfd4da"


def bar_chart(df, category, value, value_title, *, horizontal=True, suffix="%",
              value_format=".2f", hover_fields=(), title=None, height=None):
    """Single-series bar chart with the leading bar highlighted.

    Horizontal charts are sorted so the largest value sits at the top;
    vertical charts keep the row order of `df` (useful for ordered buckets).
    hover_fields: (label, column, d3-format) tuples added to the tooltip.
    """
    data = df.sort_values(value) if horizontal else df
    values = data[value]
    colors = [ACCENT if v == values.max() else MUTED for v in values]
    labels = [f"{v:{value_format}}{suffix}" for v in values]

    hover = [f"<b>%{{{'y' if horizontal else 'x'}}}</b>",
             f"{value_title}: %{{{'x' if horizontal else 'y'}:{value_format}}}{suffix}"]
    hover += [f"{label}: %{{customdata[{i}]{fmt}}}" for i, (label, _, fmt) in enumerate(hover_fields)]
    customdata = data[[column for _, column, _ in hover_fields]].to_numpy() if hover_fields else None

    bar = go.Bar(
        x=values if horizontal else data[category],
        y=data[category] if horizontal else values,
        orientation="h" if horizontal else "v",
        marker=dict(color=colors, line=dict(width=0)),
        text=labels,
        textposition="outside",
        textfont=dict(color=TEXT_SECONDARY, size=12),
        cliponaxis=False,
        customdata=customdata,
        hovertemplate="<br>".join(hover) + "<extra></extra>",
    )
    fig = go.Figure(bar)

    value_axis = dict(
        title=dict(text=value_title, font=dict(size=12, color=TEXT_SECONDARY)),
        range=[0, values.max() * 1.18],
        ticksuffix=suffix,
        showgrid=True,
        gridcolor=GRID,
        zeroline=False,
        tickfont=dict(color=TEXT_SECONDARY, size=11),
        fixedrange=True,
    )
    category_axis = dict(
        showgrid=False,
        showline=True,
        linecolor=BASELINE,
        ticks="",
        tickfont=dict(color=TEXT, size=12),
        automargin=True,
        fixedrange=True,
    )

    bar_count = len(data)
    fig.update_layout(
        template="plotly_white",
        height=height or (36 * bar_count + 72 if horizontal else 340),
        margin=dict(l=8, r=16, t=64 if title else 8, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, color=TEXT),
        bargap=0.42,
        barcornerradius=4,
        showlegend=False,
        hoverlabel=dict(bgcolor="white", bordercolor=GRID, font=dict(family=FONT, size=13, color=TEXT)),
        xaxis=value_axis if horizontal else category_axis,
        yaxis=category_axis if horizontal else value_axis,
    )
    if title:
        fig.update_layout(title=dict(text=title, x=0, xanchor="left", font=dict(size=18)))
    return fig
