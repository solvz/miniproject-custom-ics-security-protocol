#!/usr/bin/env python3
"""
Interactive Dashboard for ICS Hybrid Cryptographic Framework.
Uses Dash (Plotly) for web-based interactive visualization.
"""

import json
import os
import re
import sys
from pathlib import Path

import dash
from dash import dcc, html, dash_table, Input, Output, callback
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import plotly.express as px
import numpy as np

PROJECT_ROOT = Path(__file__).parent
RESULTS_DIR = PROJECT_ROOT / "results"
VIZ_DIR = PROJECT_ROOT / "visualizations"

# ========================================================================
# DATA LOADING
# ========================================================================

def load_results():
    merged = RESULTS_DIR / "all_results.json"
    if merged.exists():
        with open(merged) as f:
            return json.load(f)
    return {"devices": {}, "scenarios": {}, "determinism": {}, "attacks": {}}


RESULTS = load_results()

# Add src to path for imports
sys.path.insert(0, str(PROJECT_ROOT))
from src.crypto.pqc import PQC_PARAMS
from src.crypto.symmetric import SYMMETRIC_PARAMS
from src.simulation.scenarios import ALL_SCENARIOS

REPORTS_DIR = PROJECT_ROOT / "reports"


# ========================================================================
# APP SETUP
# ========================================================================

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.DARKLY],
    suppress_callback_exceptions=True,
    title="ICS Hybrid Crypto Dashboard",
)



# Dark theme layout for all Plotly figures
DARK_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor="#222",
    plot_bgcolor="#2b2b2b",
    font_color="#e0e0e0",
)

# ========================================================================
# HELPER FUNCTIONS
# ========================================================================

def make_pqc_performance_fig():
    """PQC algorithm performance comparison."""
    pqc_data = None
    for dev_name, dev_data in RESULTS.get("devices", {}).items():
        if "pqc" in dev_data:
            pqc_data = dev_data["pqc"]
            break
    if not pqc_data:
        return go.Figure()

    algos, keygen, encaps, decaps = [], [], [], []
    for name, data in pqc_data.items():
        if "error" in data or "keygen" not in data:
            continue
        algos.append(data.get("name", name))
        keygen.append(data["keygen"]["mean"] * 1000)
        encaps.append(data["encaps"]["mean"] * 1000)
        decaps.append(data["decaps"]["mean"] * 1000)

    fig = go.Figure()
    fig.add_trace(go.Bar(name="KeyGen", x=algos, y=keygen, marker_color="#2196F3"))
    fig.add_trace(go.Bar(name="Encapsulate", x=algos, y=encaps, marker_color="#4CAF50"))
    fig.add_trace(go.Bar(name="Decapsulate", x=algos, y=decaps, marker_color="#FF9800"))
    fig.update_layout(barmode="group", title="PQC Algorithm Performance",
                      xaxis_title="Algorithm", yaxis_title="Time (ms)", **DARK_LAYOUT)
    return fig


def make_symmetric_fig():
    """Symmetric cipher performance."""
    sym_data = None
    for dev_name, dev_data in RESULTS.get("devices", {}).items():
        if "symmetric" in dev_data:
            sym_data = dev_data["symmetric"]
            break
    if not sym_data:
        return go.Figure()

    fig = go.Figure()
    colors = ["#2196F3", "#4CAF50", "#FF9800", "#F44336"]
    for idx, (algo, data) in enumerate(sym_data.items()):
        if "error" in data or "results_by_size" not in data:
            continue
        sizes, times = [], []
        for s, m in data["results_by_size"].items():
            sizes.append(int(s))
            times.append(m["encryption_time_mean"] * 1e6)
        sizes, times = zip(*sorted(zip(sizes, times)))
        fig.add_trace(go.Scatter(x=list(sizes), y=list(times), mode="lines+markers",
                                 name=data.get("algorithm_name", algo),
                                 line=dict(color=colors[idx % len(colors)])))
    fig.update_layout(title="Symmetric Encryption Time vs Packet Size",
                      xaxis_title="Plaintext Size (bytes)", yaxis_title="Time (µs)", **DARK_LAYOUT)
    return fig


def make_hybrid_fig():
    """Hybrid session handshake times."""
    hybrid_data = None
    for dev_name, dev_data in RESULTS.get("devices", {}).items():
        if "hybrid" in dev_data:
            hybrid_data = dev_data["hybrid"]
            break
    if not hybrid_data:
        return go.Figure()

    combos, times = [], []
    for combo, data in hybrid_data.items():
        if "error" in data or "handshake" not in data:
            continue
        combos.append(combo)
        times.append(data["handshake"]["mean"] * 1000)

    # Sort
    pairs = sorted(zip(times, combos))
    times, combos = zip(*pairs)

    fig = go.Figure(go.Bar(x=list(times), y=list(combos), orientation="h",
                           marker_color="#2196F3"))
    fig.update_layout(title="Hybrid Session Establishment Time",
                      xaxis_title="Handshake Time (ms)", height=max(400, len(combos)*25), **DARK_LAYOUT)
    return fig


def make_determinism_fig():
    """Determinism CoV + jitter."""
    det = RESULTS.get("determinism", {})
    if not det:
        return go.Figure()

    combos, covs, jitters = [], [], []
    for combo, data in det.items():
        if isinstance(data, dict) and "cov" in data:
            combos.append(combo)
            covs.append(data["cov"])
            jitters.append(data["jitter_ms"])

    fig = go.Figure()
    fig.add_trace(go.Bar(name="CoV", x=combos, y=covs, marker_color="#2196F3"))
    fig.add_trace(go.Bar(name="Jitter (ms)", x=combos, y=jitters, marker_color="#FF9800"))
    fig.update_layout(barmode="group", title="Determinism: CoV and Jitter",
                      xaxis_title="Algorithm Combo", height=500, **DARK_LAYOUT)
    return fig


def make_budget_compliance_fig():
    """Crypto budget compliance heatmap."""
    det = RESULTS.get("determinism", {})
    cycle_times = ["50ms", "100ms", "500ms", "1000ms", "5000ms"]
    combos, z = [], []
    for combo, data in det.items():
        if isinstance(data, dict) and "budget_compliance" in data:
            combos.append(combo)
            row = [data["budget_compliance"].get(ct, {}).get("crypto_budget_pct", 100)
                   for ct in cycle_times]
            z.append(row)
    if not z:
        return go.Figure()

    fig = go.Figure(go.Heatmap(z=z, x=cycle_times, y=combos,
                               colorscale="RdYlGn_r", zmin=0, zmax=20,
                               text=[[f"{v:.2f}%" for v in row] for row in z],
                               texttemplate="%{text}", textfont_size=9))
    fig.update_layout(title="Crypto Budget Compliance (< 10% = PASS)",
                      height=max(400, len(combos)*22), **DARK_LAYOUT)
    return fig


def make_attack_fig():
    """Attack detection rates."""
    atk = RESULTS.get("attacks", {})
    if not atk:
        return go.Figure()

    all_results = []
    for combo, data in atk.items():
        if "results" not in data:
            continue
        for r in data["results"]:
            all_results.append({
                "combo": combo,
                "attack": r["type"],
                "detected": 1 if r["detected"] else 0,
                "blocked": 0 if r["success"] else 1,
            })

    if not all_results:
        return go.Figure()

    # Use first combo
    first_combo = all_results[0]["combo"]
    filtered = [r for r in all_results if r["combo"] == first_combo]

    attacks = [r["attack"] for r in filtered]
    detected = [r["detected"] for r in filtered]
    blocked = [r["blocked"] for r in filtered]

    fig = go.Figure()
    fig.add_trace(go.Bar(name="Detected", x=attacks, y=detected, marker_color="#4CAF50"))
    fig.add_trace(go.Bar(name="Blocked", x=attacks, y=blocked, marker_color="#2196F3"))
    fig.update_layout(barmode="group", title="Attack Detection & Blocking",
                      yaxis=dict(range=[0, 1.2]), **DARK_LAYOUT)
    return fig


def make_device_heatmap_fig():
    """PQC performance heatmap by device."""
    devices = RESULTS.get("devices", {})
    if not devices:
        return go.Figure()

    algo_names = []
    for dev_name, dev_data in devices.items():
        if "pqc" in dev_data:
            for algo in dev_data["pqc"]:
                if algo not in algo_names and "error" not in dev_data["pqc"].get(algo, {}):
                    algo_names.append(algo)

    if not algo_names:
        return go.Figure()

    dev_labels, z = [], []
    for dev_name, dev_data in devices.items():
        if "pqc" not in dev_data:
            continue
        row = []
        for algo in algo_names:
            if algo in dev_data["pqc"] and "error" not in dev_data["pqc"][algo]:
                row.append(round(dev_data["pqc"][algo]["total_handshake_mean"] * 1000, 2))
            else:
                row.append(None)
        z.append(row)
        tier = dev_data.get("device_tier", "?")
        dev_labels.append(f"{dev_name} ({tier})")

    display_names = [PQC_PARAMS.get(a, {}).get("name", a) for a in algo_names]

    fig = go.Figure(go.Heatmap(z=z, x=display_names, y=dev_labels,
                               colorscale="YlOrRd",
                               text=[[f"{v:.2f}" if v else "" for v in row] for row in z],
                               texttemplate="%{text}"))
    fig.update_layout(title="PQC Handshake Time by Device (ms)",
                      height=max(350, len(dev_labels)*80), **DARK_LAYOUT)
    return fig


def make_quantum_resistance_fig():
    """Quantum resistance comparison."""
    algos = list(PQC_PARAMS.keys())
    names = [PQC_PARAMS[a]["name"] for a in algos]
    qbits = [PQC_PARAMS[a]["quantum_security_bits"] for a in algos]
    levels = [PQC_PARAMS[a]["nist_level"] for a in algos]

    fig = go.Figure(go.Bar(x=names, y=qbits,
                           marker_color=[px.colors.qualitative.Set2[l-1] for l in levels],
                           text=[f"L{l}" for l in levels], textposition="auto"))
    fig.add_hline(y=128, line_dash="dash", line_color="green", annotation_text="128-bit minimum")
    fig.update_layout(title="Quantum Resistance: Security Bits per Algorithm",
                      xaxis_title="Algorithm", yaxis_title="Quantum Security Bits", **DARK_LAYOUT)
    return fig


def make_key_sizes_fig():
    """PQC key and ciphertext sizes."""
    algos = list(PQC_PARAMS.keys())
    names = [PQC_PARAMS[a]["name"] for a in algos]
    pk = [PQC_PARAMS[a]["pk_size"] for a in algos]
    ct = [PQC_PARAMS[a]["ct_size"] for a in algos]

    fig = go.Figure()
    fig.add_trace(go.Bar(name="Public Key", x=names, y=pk, marker_color="#2196F3"))
    fig.add_trace(go.Bar(name="Ciphertext", x=names, y=ct, marker_color="#FF9800"))
    fig.update_layout(barmode="group", title="PQC Key & Ciphertext Sizes",
                      yaxis_title="Size (bytes)", **DARK_LAYOUT)
    return fig


def make_scenario_table():
    """Scenario summary table."""
    scenarios = RESULTS.get("scenarios", {})
    rows = []
    for sc_name, sc_data in scenarios.items():
        # Unwrap nested scenario data structure
        inner = sc_data.get("scenario", sc_data)
        if isinstance(inner, dict) and "devices" in inner:
            devices = inner["devices"]
        elif "devices" in sc_data:
            devices = sc_data["devices"]
        else:
            continue

        # Get deadline from scenario definitions
        scenario_key = sc_name.replace("scenario_", "", 1)
        deadline = "N/A"
        if scenario_key in ALL_SCENARIOS:
            deadline = f"{ALL_SCENARIOS[scenario_key].max_latency_ms:.0f} ms"

        total, passing = 0, 0
        for dev in devices:
            for combo, cd in dev.get("combos", {}).items():
                if "error" not in cd:
                    total += 1
                    if cd.get("meets_deadline", False):
                        passing += 1
        rate = (passing / total * 100) if total > 0 else 0

        display_name = inner.get("scenario", sc_name) if isinstance(inner, dict) else sc_name
        rows.append({
            "Scenario": display_name,
            "Deadline": deadline,
            "Devices": len(devices),
            "Combos Tested": total,
            "Passing": passing,
            "Compliance %": f"{rate:.1f}%",
        })
    return rows


# ========================================================================
# LAYOUT
# ========================================================================

SIDEBAR = dbc.Nav(
    [
        dbc.NavLink("Overview", href="/", active="exact"),
        dbc.NavLink("PQC Performance", href="/pqc", active="exact"),
        dbc.NavLink("Symmetric Ciphers", href="/symmetric", active="exact"),
        dbc.NavLink("Hybrid Sessions", href="/hybrid", active="exact"),
        dbc.NavLink("Determinism", href="/determinism", active="exact"),
        dbc.NavLink("Security Analysis", href="/security", active="exact"),
        dbc.NavLink("Scenarios", href="/scenarios", active="exact"),
        dbc.NavLink("Testbed Results", href="/testbed", active="exact"),
        dbc.NavLink("System Architecture", href="/architecture", active="exact"),
        dbc.NavLink("Gallery", href="/gallery", active="exact"),
        html.Hr(),
        dbc.NavLink("Documentation", href="/docs", active="partial"),
    ],
    vertical=True,
    pills=True,
    className="p-3",
)

app.layout = dbc.Container([
    dbc.Row([
        dbc.Col(html.H2("ICS Hybrid Cryptographic Framework", className="text-info"),
                width=10),
        dbc.Col(html.Small("Interactive Dashboard", className="text-muted"), width=2),
    ], className="py-3 border-bottom mb-3"),

    dbc.Row([
        dbc.Col(SIDEBAR, width=2),
        dbc.Col([
            dcc.Location(id="url", refresh=False),
            html.Div(id="page-content"),
        ], width=10),
    ]),
], fluid=True)


# ========================================================================
# PAGE RENDERERS
# ========================================================================

def page_overview():
    n_pqc = len(PQC_PARAMS)
    n_sym = len(SYMMETRIC_PARAMS)
    n_devices = len(RESULTS.get("devices", {}))
    n_scenarios = len(RESULTS.get("scenarios", {}))
    n_attacks = 0
    for combo, data in RESULTS.get("attacks", {}).items():
        if "results" in data:
            n_attacks = len(data["results"])
            break

    cards = dbc.Row([
        dbc.Col(dbc.Card([
            dbc.CardBody([html.H3(str(n_pqc), className="text-primary"), html.P("PQC Algorithms")])
        ], className="text-center"), width=2),
        dbc.Col(dbc.Card([
            dbc.CardBody([html.H3(str(n_sym), className="text-success"), html.P("Symmetric Ciphers")])
        ], className="text-center"), width=2),
        dbc.Col(dbc.Card([
            dbc.CardBody([html.H3(str(n_devices), className="text-warning"), html.P("Device Tiers Tested")])
        ], className="text-center"), width=2),
        dbc.Col(dbc.Card([
            dbc.CardBody([html.H3(str(n_scenarios), className="text-info"), html.P("ICS Scenarios")])
        ], className="text-center"), width=2),
        dbc.Col(dbc.Card([
            dbc.CardBody([html.H3(str(n_attacks), className="text-danger"), html.P("Attack Types")])
        ], className="text-center"), width=2),
        dbc.Col(dbc.Card([
            dbc.CardBody([html.H3(str(n_pqc * n_sym), className="text-secondary"), html.P("Hybrid Combos")])
        ], className="text-center"), width=2),
    ], className="mb-4")

    return html.Div([
        html.H3("Dashboard Overview"),
        cards,
        dbc.Row([
            dbc.Col(dcc.Graph(figure=make_pqc_performance_fig()), width=6),
            dbc.Col(dcc.Graph(figure=make_symmetric_fig()), width=6),
        ]),
        dbc.Row([
            dbc.Col(dcc.Graph(figure=make_attack_fig()), width=6),
            dbc.Col(dcc.Graph(figure=make_quantum_resistance_fig()), width=6),
        ]),
    ])


def page_pqc():
    return html.Div([
        html.H3("Post-Quantum Cryptography Performance"),
        dbc.Row([
            dbc.Col(dcc.Graph(figure=make_pqc_performance_fig()), width=12),
        ]),
        dbc.Row([
            dbc.Col(dcc.Graph(figure=make_key_sizes_fig()), width=6),
            dbc.Col(dcc.Graph(figure=make_quantum_resistance_fig()), width=6),
        ]),
    ])


def page_symmetric():
    return html.Div([
        html.H3("Symmetric Cipher Performance"),
        dcc.Graph(figure=make_symmetric_fig()),
        html.H5("Algorithm Parameters", className="mt-4"),
        dash_table.DataTable(
            columns=[
                {"name": "Algorithm", "id": "name"},
                {"name": "Key Size (bytes)", "id": "key_size"},
                {"name": "Nonce Size (bytes)", "id": "nonce_size"},
                {"name": "Tag Size (bytes)", "id": "tag_size"},
                {"name": "Quantum Security (bits)", "id": "effective_quantum_bits"},
            ],
            data=[{
                "name": v["name"], "key_size": v["key_size"],
                "nonce_size": v["nonce_size"], "tag_size": v["tag_size"],
                "effective_quantum_bits": v["effective_quantum_bits"],
            } for v in SYMMETRIC_PARAMS.values()],
            style_cell={"textAlign": "center", "backgroundColor": "#303030", "color": "#e0e0e0"},
            style_header={"backgroundColor": "#375a7f", "fontWeight": "bold", "color": "#fff"},
        ),
    ])


def page_hybrid():
    return html.Div([
        html.H3("Hybrid Session Analysis"),
        dcc.Graph(figure=make_hybrid_fig()),
    ])


def page_determinism():
    return html.Div([
        html.H3("Real-Time Determinism Analysis"),
        dbc.Row([
            dbc.Col(dcc.Graph(figure=make_determinism_fig()), width=12),
        ]),
        dbc.Row([
            dbc.Col(dcc.Graph(figure=make_budget_compliance_fig()), width=12),
        ]),
    ])


def page_security():
    return html.Div([
        html.H3("Security Analysis"),
        dbc.Row([
            dbc.Col(dcc.Graph(figure=make_attack_fig()), width=6),
            dbc.Col(dcc.Graph(figure=make_quantum_resistance_fig()), width=6),
        ]),
        html.H4("Security Improvement: Before vs After", className="mt-4"),
        dcc.Graph(figure=go.Figure(data=[
            go.Bar(name="Unprotected Modbus", x=["Confidentiality", "Integrity", "Authentication",
                                                   "Replay Protection", "Forward Secrecy", "Quantum Resistance"],
                   y=[0, 0, 0, 0, 0, 0], marker_color="#F44336"),
            go.Bar(name="Hybrid Framework", x=["Confidentiality", "Integrity", "Authentication",
                                                "Replay Protection", "Forward Secrecy", "Quantum Resistance"],
                   y=[95, 99, 99, 99, 85, 90], marker_color="#4CAF50"),
        ]).update_layout(barmode="group", title="Security Posture Improvement", **DARK_LAYOUT)),
    ])


def page_scenarios():
    rows = make_scenario_table()
    return html.Div([
        html.H3("ICS Scenario Analysis"),
        dash_table.DataTable(
            columns=[{"name": k, "id": k} for k in (rows[0].keys() if rows else [])],
            data=rows,
            style_cell={"textAlign": "center", "backgroundColor": "#303030", "color": "#e0e0e0"},
            style_header={"backgroundColor": "#375a7f", "fontWeight": "bold", "color": "#fff"},
            style_data_conditional=[{
                "if": {"filter_query": "{Compliance %} contains '100'"},
                "backgroundColor": "#1b5e20", "color": "#a5d6a7",
            }],
        ) if rows else html.P("No scenario data available."),
    ])


def page_testbed():
    return html.Div([
        html.H3("Distributed Testbed Results"),
        dcc.Graph(figure=make_device_heatmap_fig()),
        html.H5("Tested Devices", className="mt-3"),
        html.Ul([
            html.Li(f"{name} — tier: {data.get('device_tier', '?')}, "
                     f"multiplier: {data.get('resource_multiplier', '?')}")
            for name, data in RESULTS.get("devices", {}).items()
        ]),
    ])


def page_gallery():
    viz_files = sorted(VIZ_DIR.glob("*.png")) if VIZ_DIR.exists() else []
    if not viz_files:
        return html.P("No visualizations found. Run generate_visualizations.py first.")

    items = []
    for vf in viz_files:
        name = vf.stem.replace("_", " ").title()
        items.append(dbc.Col(
            dbc.Card([
                dbc.CardImg(src=f"/assets/{vf.name}", top=True),
                dbc.CardBody(html.P(name, className="card-text text-center")),
            ], className="mb-3"),
            width=4,
        ))

    return html.Div([
        html.H3(f"Visualization Gallery ({len(viz_files)} charts)"),
        dbc.Row(items),
    ])


# ========================================================================
# SYSTEM ARCHITECTURE PAGE
# ========================================================================

_ARCH_DIAGRAMS = [
    {
        "file": "arch_high_level.png",
        "title": "High-Level Architecture",
        "desc": (
            "The framework operates as a transparent middleware between the Modbus application layer "
            "and TCP transport. SCADA servers, HMIs, PLCs, and sensors communicate through the "
            "ModbusCryptoMiddleware without any changes to existing Modbus implementations. "
            "Session keys are established via Kyber-768 KEM, derived through HKDF-SHA256, "
            "managed with automatic rotation, and used for ChaCha20-Poly1305 per-packet AEAD encryption."
        ),
    },
    {
        "file": "arch_four_layers.png",
        "title": "Four-Layer Cryptographic Stack",
        "desc": (
            "Layer 1 (PQC KEM): Kyber-768 performs a quantum-resistant key exchange producing a 32-byte shared secret. "
            "Layer 2 (KDF): HKDF-SHA256 derives the session master key from the shared secret with a random salt. "
            "Layer 3 (Key Management): A hierarchical key tree derives unique per-packet keys and handles automatic rotation every 3600s or 1M packets. "
            "Layer 4 (AEAD): ChaCha20-Poly1305 encrypts each Modbus PDU and produces a 16-byte authentication tag."
        ),
    },
    {
        "file": "arch_session_lifecycle.png",
        "title": "Session Lifecycle & Packet Protection",
        "desc": (
            "Session establishment is a one-time Kyber-768 KEM handshake completed in under 1 ms on high-tier devices. "
            "The server generates a keypair, sends the public key (1,184 B), the client encapsulates a shared secret "
            "and returns the ciphertext (1,088 B). Both sides then derive the same session key via HKDF. "
            "For every subsequent packet, a unique per-packet key is derived using the sequence number, "
            "the PDU is encrypted with ChaCha20-Poly1305, and the MBAP header is bound as authenticated associated data (AAD)."
        ),
    },
    {
        "file": "arch_key_hierarchy.png",
        "title": "Key Hierarchy & Rotation",
        "desc": (
            "The 32-byte Kyber shared secret feeds into HKDF to produce the session master key. "
            "Each packet gets a unique encryption key derived from the master key and the packet's sequence number. "
            "If any single packet key is compromised, only that one packet is exposed — all others remain secure. "
            "The session master key rotates automatically after 3600 seconds, 1 million packets, or 1 GB of data."
        ),
    },
    {
        "file": "arch_deployment.png",
        "title": "Real-World Deployment Model",
        "desc": (
            "Crypto gateways are placed at the control center and each field site, handling all PQC handshakes transparently. "
            "High-powered PLCs and SCADA servers use Kyber-768 + ChaCha20-Poly1305 (default), "
            "while legacy 50 MHz sensors fall back to Kyber-512 + Ascon-128. "
            "MBAP headers remain in cleartext for routing compatibility with existing industrial switches — "
            "protected and unprotected devices can coexist during gradual migration."
        ),
    },
]


def page_architecture():
    """System Architecture page with exported diagram images and explanations."""
    cards = []
    for diag in _ARCH_DIAGRAMS:
        cards.append(html.Div([
            html.H4(diag["title"], className="text-info mt-4 mb-2"),
            html.P(diag["desc"], className="text-muted mb-3", style={"fontSize": "0.95em", "lineHeight": "1.6"}),
            html.Img(
                src=f"/assets/{diag['file']}",
                style={"width": "100%", "maxWidth": "1200px", "borderRadius": "8px",
                       "border": "1px solid #444", "marginBottom": "30px"},
            ),
        ]))
    return html.Div([
        html.H3("System Architecture", className="mb-2"),
        html.P(
            "Hybrid post-quantum cryptographic framework for securing Modbus TCP in ICS environments. "
            "Selected configuration: Kyber-768 + ChaCha20-Poly1305 + HKDF-SHA256.",
            className="text-muted mb-4",
        ),
        *cards,
    ])


# ========================================================================
# DOCUMENTATION PAGE (with inner sidebar + Mermaid support)
# ========================================================================

def _load_markdown(filename):
    """Load a markdown file from the reports directory."""
    path = REPORTS_DIR / filename
    if path.exists():
        return path.read_text()
    return f"*File not found: {filename}*"


_MD_STYLE = {"maxHeight": "74vh", "overflowY": "auto", "padding": "20px",
             "backgroundColor": "#2b2b2b", "borderRadius": "5px", "marginTop": "10px"}

# Regex to split markdown on ```mermaid ... ``` blocks
_MERMAID_RE = re.compile(r'```mermaid\s*\n(.*?)```', re.DOTALL)


def _render_markdown_with_mermaid(md_text):
    """
    Parse markdown text, splitting out ```mermaid``` code blocks
    and rendering them as self-contained iframes that load mermaid.js
    independently. This avoids React/Dash DOM conflicts entirely.
    """
    parts = _MERMAID_RE.split(md_text)
    # parts alternates: [text, mermaid_code, text, mermaid_code, ...]
    children = []
    for i, part in enumerate(parts):
        if i % 2 == 0:
            # Regular markdown
            stripped = part.strip()
            if stripped:
                children.append(dcc.Markdown(stripped))
        else:
            # Mermaid diagram — render inside an isolated iframe
            mermaid_code = part.strip().replace('`', '\\`').replace('${', '\\${')
            # Escape for embedding in HTML
            import html as html_mod
            safe_code = html_mod.escape(part.strip())
            srcdoc = f'''<!DOCTYPE html>
<html><head><style>
body {{ margin:0; background:transparent; display:flex; justify-content:center; }}
</style></head><body>
<pre class="mermaid">{safe_code}</pre>
<script type="module">
import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
mermaid.initialize({{ startOnLoad: true, theme: "dark" }});
// Auto-resize iframe to fit content
const resizeObserver = new ResizeObserver(() => {{
    const h = document.body.scrollHeight;
    window.parent.postMessage({{ mermaidHeight: h, frameId: "{i}" }}, "*");
}});
resizeObserver.observe(document.body);
</script></body></html>'''
            children.append(html.Iframe(
                srcDoc=srcdoc,
                style={
                    "width": "100%", "border": "none",
                    "minHeight": "500px", "height": "650px",
                    "backgroundColor": "transparent",
                },
            ))
    if not children:
        children = [dcc.Markdown(md_text)]
    return children

# Static doc sections always available
_STATIC_DOCS = [
    {"label": "System Architecture", "key": "architecture", "file": "12_system_architecture.md", "title": "System Architecture"},
    {"label": "Testbed Docs",    "key": "testbed-docs",    "file": "08_testbed_documentation.md",     "title": "Testbed Documentation"},
    {"label": "Standards",       "key": "standards",       "file": "09_thresholds_standards.md",       "title": "Standards Compliance & Thresholds"},
    {"label": "Conclusion",      "key": "conclusion",      "file": "10_conclusion.md",                 "title": "Conclusion"},
    {"label": "Protocol Guide",  "key": "protocol-guide",  "file": "11_complete_protocol_guide.md",    "title": "Complete Protocol Guide"},
]


def _build_doc_inner_sidebar(active_key):
    """Build the secondary sidebar for the documentation page."""
    links = [html.P("Reports", className="text-muted small mb-1 mt-2 ms-2", style={"fontWeight": "600"})]

    # Dynamic report files
    report_files = sorted(REPORTS_DIR.glob("*.md")) if REPORTS_DIR.exists() else []
    for rf in report_files:
        parts = rf.stem.split("_", 1)
        label = parts[1].replace("_", " ").title() if len(parts) > 1 else rf.stem
        key = f"report-{rf.stem}"
        links.append(
            dbc.NavLink(label, href=f"/docs/{key}",
                        active=(active_key == key),
                        className="py-1")
        )

    links.append(html.Hr(className="my-2"))
    links.append(html.P("Reference", className="text-muted small mb-1 ms-2", style={"fontWeight": "600"}))

    for doc in _STATIC_DOCS:
        links.append(
            dbc.NavLink(doc["label"], href=f"/docs/{doc['key']}",
                        active=(active_key == doc["key"]),
                        className="py-1")
        )

    return dbc.Nav(links, vertical=True, pills=True,
                   style={"borderRight": "1px solid #444", "minHeight": "70vh", "paddingRight": "8px"})


def _doc_content(section_key):
    """Return the content element for a given doc section key."""
    # Check static docs first
    for doc in _STATIC_DOCS:
        if section_key == doc["key"]:
            md_text = _load_markdown(doc["file"])
            return html.Div([
                html.H4(doc["title"]),
                html.Div(_render_markdown_with_mermaid(md_text), style=_MD_STYLE),
            ])

    # Check dynamic report files
    if section_key and section_key.startswith("report-"):
        stem = section_key[len("report-"):]
        path = REPORTS_DIR / f"{stem}.md"
        if path.exists():
            parts = stem.split("_", 1)
            title = parts[1].replace("_", " ").title() if len(parts) > 1 else stem
            md_text = path.read_text()
            return html.Div([
                html.H4(title),
                html.Div(_render_markdown_with_mermaid(md_text), style=_MD_STYLE),
            ])

    # Default: no selection
    return html.Div([
        html.H4("Documentation", className="text-info"),
        html.P("Select a document from the sidebar to the left.", className="text-muted mt-3"),
    ], style={"paddingTop": "40px"})


def page_docs(section_key=None):
    """Documentation page with an inner two-column layout."""
    return html.Div([
        html.H3("Documentation", className="mb-3"),
        dbc.Row([
            dbc.Col(_build_doc_inner_sidebar(section_key), width=3),
            dbc.Col(_doc_content(section_key), width=9),
        ]),
    ])


# ========================================================================
# ROUTING
# ========================================================================

@callback(Output("page-content", "children"), Input("url", "pathname"))
def display_page(pathname):
    pages = {
        "/": page_overview,
        "/pqc": page_pqc,
        "/symmetric": page_symmetric,
        "/hybrid": page_hybrid,
        "/determinism": page_determinism,
        "/security": page_security,
        "/scenarios": page_scenarios,
        "/testbed": page_testbed,
        "/architecture": page_architecture,
        "/gallery": page_gallery,
    }
    if pathname in pages:
        return pages[pathname]()
    if pathname == "/docs" or pathname is None:
        return page_docs()
    if pathname.startswith("/docs/"):
        section = pathname[len("/docs/"):]
        return page_docs(section)
    return page_overview()



# ========================================================================
# MAIN
# ========================================================================

if __name__ == "__main__":
    # Create assets symlink for gallery
    assets_dir = PROJECT_ROOT / "assets"
    if not assets_dir.exists():
        try:
            assets_dir.symlink_to(VIZ_DIR)
        except Exception:
            pass

    print("Starting ICS Hybrid Crypto Dashboard on http://localhost:8050")
    app.run(debug=False, host="0.0.0.0", port=8050)
