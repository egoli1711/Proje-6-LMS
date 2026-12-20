"""Modern EdTech SaaS design system and CSS theme injection."""

from __future__ import annotations

import streamlit as st

COLORS = {
    "primary": "#2563EB",
    "secondary": "#0F172A",
    "accent": "#14B8A6",
    "indigo": "#6366F1",
    "background": "#F4F7FB",
    "surface": "#FFFFFF",
    "text": "#0F172A",
    "muted": "#64748B",
    "success": "#16A34A",
    "warning": "#F59E0B",
    "error": "#DC2626",
}

_CATEGORY_STYLES: dict[str, tuple[str, str]] = {
    "programming": ("linear-gradient(135deg, #1D4ED8 0%, #3B82F6 55%, #06B6D4 100%)", "💻"),
    "ai": ("linear-gradient(135deg, #4F46E5 0%, #7C3AED 55%, #EC4899 100%)", "🤖"),
    "data": ("linear-gradient(135deg, #0F766E 0%, #14B8A6 60%, #38BDF8 100%)", "📊"),
    "backend": ("linear-gradient(135deg, #0F172A 0%, #1E3A8A 60%, #2563EB 100%)", "⚙️"),
    "design": ("linear-gradient(135deg, #BE185D 0%, #F43F5E 60%, #FB923C 100%)", "🎨"),
}


def category_visual(category: str | None) -> tuple[str, str]:
    """Return (css_gradient, emoji) tailored to the course category."""
    key = (category or "").strip().lower()
    for match, style in _CATEGORY_STYLES.items():
        if match in key:
            return style
    return ("linear-gradient(135deg, #2563EB 0%, #14B8A6 100%)", "📘")


def user_initials(full_name: str | None) -> str:
    """Extract up to 2 uppercase initials for avatar circles."""
    parts = [p for p in (full_name or "U").strip().split() if p]
    if not parts:
        return "U"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def inject_theme() -> None:
    """Inject refined EdTech SaaS CSS matching the LMS color system."""
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {{
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }}
        .stApp {{
            background: radial-gradient(circle at top right, rgba(37, 99, 235, 0.05), transparent 38%),
                        radial-gradient(circle at bottom left, rgba(20, 184, 166, 0.05), transparent 35%),
                        {COLORS['background']};
            color: {COLORS['text']};
        }}
        #MainMenu, footer {{
            visibility: hidden;
        }}
        .block-container {{
            padding-top: 1.4rem;
            padding-bottom: 2.5rem;
            max-width: 1260px;
        }}
        section[data-testid="stSidebar"] {{
            background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 100%);
            border-right: 1px solid #E2E8F0;
        }}
        .lms-hero {{
            position: relative;
            overflow: hidden;
            background: linear-gradient(125deg, #0F172A 0%, #1E3A8A 52%, #2563EB 88%, #0EA5E9 100%);
            color: #FFFFFF;
            padding: 1.65rem 2rem;
            border-radius: 18px;
            margin-bottom: 1.4rem;
            box-shadow: 0 14px 32px rgba(30, 58, 138, 0.16);
        }}
        .lms-hero::after {{
            content: '';
            position: absolute;
            top: -50px;
            right: -40px;
            width: 210px;
            height: 210px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(20, 184, 166, 0.32) 0%, transparent 70%);
            pointer-events: none;
        }}
        .lms-hero h1 {{
            color: #FFFFFF !important;
            margin: 0;
            font-size: 1.78rem;
            font-weight: 800;
            letter-spacing: -0.02em;
        }}
        .lms-hero p {{
            color: #DBEAFE;
            margin: 0.4rem 0 0 0;
            font-size: 0.96rem;
            font-weight: 400;
        }}
        .lms-card {{
            background: {COLORS['surface']};
            border: 1px solid #E2E8F0;
            border-radius: 16px;
            padding: 1.2rem 1.3rem;
            box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
            margin-bottom: 0.95rem;
            transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;
        }}
        .lms-card:hover {{
            transform: translateY(-2px);
            box-shadow: 0 10px 26px rgba(15, 23, 42, 0.08);
            border-color: #CBD5E1;
        }}
        .lms-kpi-card {{
            position: relative;
            background: {COLORS['surface']};
            border: 1px solid #E2E8F0;
            border-radius: 16px;
            padding: 1.15rem 1.25rem;
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
            margin-bottom: 1rem;
            overflow: hidden;
            transition: transform 0.16s ease, box-shadow 0.16s ease;
        }}
        .lms-kpi-card:hover {{
            transform: translateY(-2px);
            box-shadow: 0 10px 24px rgba(15, 23, 42, 0.08);
        }}
        .lms-kpi-accent-primary {{ border-top: 3px solid #2563EB; }}
        .lms-kpi-accent-teal {{ border-top: 3px solid #14B8A6; }}
        .lms-kpi-accent-indigo {{ border-top: 3px solid #6366F1; }}
        .lms-kpi-accent-emerald {{ border-top: 3px solid #10B981; }}
        .lms-kpi-accent-amber {{ border-top: 3px solid #F59E0B; }}
        .lms-kpi-top {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 0.5rem;
        }}
        .lms-kpi-icon {{
            width: 34px;
            height: 34px;
            border-radius: 10px;
            background: #EFF6FF;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 1.05rem;
        }}
        .lms-kpi-label {{
            font-size: 0.76rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: {COLORS['muted']};
        }}
        .lms-kpi-value {{
            font-size: 1.95rem;
            font-weight: 800;
            color: {COLORS['secondary']};
            margin-top: 0.35rem;
            font-variant-numeric: tabular-nums;
            letter-spacing: -0.02em;
        }}
        .lms-kpi-sub {{
            font-size: 0.82rem;
            color: #0D9488;
            margin-top: 0.2rem;
            font-weight: 600;
        }}
        .lms-badge {{
            display: inline-flex;
            align-items: center;
            padding: 0.24rem 0.7rem;
            border-radius: 999px;
            font-size: 0.73rem;
            font-weight: 700;
            letter-spacing: 0.02em;
            white-space: nowrap;
        }}
        .lms-badge-admin {{ background: #FEE2E2; color: #991B1B; }}
        .lms-badge-instructor {{ background: #DBEAFE; color: #1E40AF; }}
        .lms-badge-student {{ background: #CCFBF1; color: #0F766E; }}
        .lms-badge-published {{ background: #DCFCE7; color: #166534; }}
        .lms-badge-draft {{ background: #FEF3C7; color: #92400E; }}
        .lms-badge-archived {{ background: #E2E8F0; color: #475569; }}
        .lms-badge-hero {{
            background: rgba(255, 255, 255, 0.18);
            color: #FFFFFF;
            border: 1px solid rgba(255, 255, 255, 0.28);
            backdrop-filter: blur(6px);
        }}
        .lms-course-banner {{
            height: 98px;
            border-radius: 12px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            padding: 0.75rem 0.95rem;
            color: #FFFFFF;
            font-weight: 700;
            margin-bottom: 0.85rem;
            font-size: 0.8rem;
            box-shadow: inset 0 -18px 36px rgba(15, 23, 42, 0.18);
        }}
        .lms-course-title {{
            font-size: 1.06rem;
            font-weight: 700;
            color: {COLORS['secondary']};
            margin: 0.15rem 0;
            line-height: 1.3;
        }}
        .lms-muted {{
            color: {COLORS['muted']};
            font-size: 0.86rem;
            line-height: 1.45;
        }}
        .lms-avatar {{
            width: 40px;
            height: 40px;
            border-radius: 12px;
            background: linear-gradient(135deg, #2563EB 0%, #14B8A6 100%);
            color: #FFFFFF;
            font-weight: 800;
            font-size: 0.9rem;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }}
        .lms-feature-pill {{
            background: rgba(255, 255, 255, 0.92);
            border: 1px solid #E2E8F0;
            border-radius: 14px;
            padding: 0.9rem 1.05rem;
            margin-bottom: 0.75rem;
            box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04);
        }}
        .lms-status-pill {{
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            padding: 0.3rem 0.7rem;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 600;
        }}
        .lms-status-ok {{ background: #DCFCE7; color: #166534; }}
        .lms-status-warn {{ background: #FEF3C7; color: #92400E; }}
        .lms-status-err {{ background: #FEE2E2; color: #991B1B; }}
        .stButton > button {{
            border-radius: 10px;
            font-weight: 600;
            transition: transform 0.12s ease, box-shadow 0.12s ease;
        }}
        .stButton > button:hover {{
            transform: translateY(-1px);
        }}
        .stTabs [data-baseweb="tab-list"] {{
            gap: 0.35rem;
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 0.3rem;
        }}
        .stTabs [data-baseweb="tab"] {{
            border-radius: 8px;
            font-weight: 600;
            padding: 0.45rem 0.95rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def role_label_tr(role: str) -> str:
    return {"admin": "Yönetici", "instructor": "Eğitmen", "student": "Öğrenci"}.get(role, role)


def level_label_tr(level: str) -> str:
    return {"beginner": "Başlangıç", "intermediate": "Orta", "advanced": "İleri"}.get(level, level)


def status_label_tr(status: str) -> str:
    return {"published": "Yayında", "draft": "Taslak", "archived": "Arşivlendi"}.get(status, status)
