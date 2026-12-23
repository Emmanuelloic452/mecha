"""
Direction visuelle du dashboard.

Un tableau de bord industriel est lu debout, vite, souvent sur un ecran
d'atelier. D'ou les partis pris : une seule couleur porteuse de sens, des
chiffres en chasse fixe pour qu'ils s'alignent d'une ligne a l'autre, et
aucun aplat decoratif. Tout ce qui est colore veut dire quelque chose.

Les cinq pages importent ce module, donc elles ne peuvent pas diverger.
"""
from __future__ import annotations

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

ENCRE = "#15181C"
ATTENUE = "#6B7280"
TRAIT = "#E3E6E8"
SURFACE = "#FFFFFF"
FOND = "#F5F6F7"

ACIER = "#2F6F8F"
AMBRE = "#D98324"
VERT = "#2E7D5B"
ROUGE = "#B3261E"
PRUNE = "#6B4E8F"

SERIES = [ACIER, AMBRE, VERT, PRUNE, ROUGE]

COULEUR_PRIORITE = {"P1": ROUGE, "P2": AMBRE, "P3": ATTENUE,
                    "critique": ROUGE, "majeur": AMBRE, "mineur": ATTENUE}

_CSS = f"""
<style>
.block-container {{ padding-top: 2.4rem; padding-bottom: 3rem; max-width: 1400px; }}

h1 {{ font-size: 1.75rem !important; font-weight: 600 !important;
     letter-spacing: -0.02em; color: {ENCRE} !important; margin-bottom: .15rem !important; }}
h2 {{ font-size: 1.0rem !important; font-weight: 600 !important;
     text-transform: uppercase; letter-spacing: .08em; color: {ATTENUE} !important;
     margin-top: 2rem !important; }}
h3 {{ font-size: .95rem !important; font-weight: 600 !important; color: {ENCRE} !important; }}

.mecha-sous-titre {{ color: {ATTENUE}; font-size: .9rem; margin-bottom: 1.6rem; }}

.mecha-kpi {{
  background: {SURFACE}; border: 1px solid {TRAIT}; border-radius: 10px;
  padding: 1rem 1.1rem; height: 100%;
}}
.mecha-kpi .etiquette {{
  font-size: .68rem; text-transform: uppercase; letter-spacing: .1em;
  color: {ATTENUE}; font-weight: 600;
}}
.mecha-kpi .valeur {{
  font-size: 1.9rem; font-weight: 600; color: {ENCRE}; line-height: 1.25;
  font-variant-numeric: tabular-nums; letter-spacing: -0.02em; margin-top: .25rem;
}}
.mecha-kpi .note {{ font-size: .75rem; color: {ATTENUE}; margin-top: .1rem; }}
.mecha-kpi.alerte {{ border-left: 3px solid {ROUGE}; }}
.mecha-kpi.vigilance {{ border-left: 3px solid {AMBRE}; }}
.mecha-kpi.bon {{ border-left: 3px solid {VERT}; }}

section[data-testid="stSidebar"] {{ background: {FOND}; border-right: 1px solid {TRAIT}; }}
section[data-testid="stSidebar"] h1 {{ font-size: .8rem !important;
  text-transform: uppercase; letter-spacing: .1em; color: {ATTENUE} !important; }}

div[data-testid="stDataFrame"] {{ border: 1px solid {TRAIT}; border-radius: 10px; }}
hr {{ border-color: {TRAIT}; margin: 2rem 0 1rem; }}
#MainMenu, footer, div[data-testid="stToolbar"] {{ visibility: hidden; }}
div[data-testid="stDecoration"] {{ display: none; }}
</style>
"""

_TEMPLATE = go.layout.Template(
    layout=go.Layout(
        colorway=SERIES,
        font=dict(family="system-ui, -apple-system, Segoe UI, sans-serif",
                  size=12, color=ENCRE),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=8, r=8, t=28, b=8),
        xaxis=dict(showgrid=False, linecolor=TRAIT, ticks="outside",
                   tickcolor=TRAIT, tickfont=dict(color=ATTENUE, size=11), title=None),
        yaxis=dict(gridcolor=TRAIT, zeroline=False, linecolor="rgba(0,0,0,0)",
                   tickfont=dict(color=ATTENUE, size=11)),
        legend=dict(orientation="h", y=-0.18, x=0, title=None,
                    font=dict(size=11, color=ATTENUE)),
        hoverlabel=dict(bgcolor=SURFACE, bordercolor=TRAIT,
                        font=dict(color=ENCRE, size=12)),
        hovermode="x unified",
    )
)
pio.templates["mecha"] = _TEMPLATE
pio.templates.default = "mecha"


def appliquer(titre_page: str) -> None:
    """A appeler en toute premiere ligne de chaque page."""
    st.set_page_config(page_title=f"MECHA - {titre_page}", layout="wide",
                       initial_sidebar_state="expanded")
    st.markdown(_CSS, unsafe_allow_html=True)


def entete(titre: str, sous_titre: str) -> None:
    st.markdown(f"# {titre}")
    st.markdown(f'<p class="mecha-sous-titre">{sous_titre}</p>', unsafe_allow_html=True)


def carte_kpi(etiquette: str, valeur: str, note: str = "", etat: str = "") -> None:
    """
    Une mesure, une carte.

    etat vaut bon, vigilance ou alerte, et ne sert qu'a faire ressortir ce qui
    sort des clous. Une carte neutre reste neutre.
    """
    classe = f"mecha-kpi {etat}".strip()
    bloc_note = f'<div class="note">{note}</div>' if note else ""
    st.markdown(
        f'<div class="{classe}"><div class="etiquette">{etiquette}</div>'
        f'<div class="valeur">{valeur}</div>{bloc_note}</div>',
        unsafe_allow_html=True,
    )


def graphe(fig, hauteur: int = 320) -> None:
    """Affiche une figure en appliquant la hauteur et en masquant la barre Plotly."""
    fig.update_layout(height=hauteur)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def seuil(fig, y: float, texte: str, couleur: str = ATTENUE) -> None:
    """Ligne d'objectif ou de seuil, discrete et annotee."""
    fig.add_hline(y=y, line_dash="dot", line_color=couleur, line_width=1,
                  annotation_text=texte, annotation_position="top left",
                  annotation_font=dict(size=10, color=couleur))
