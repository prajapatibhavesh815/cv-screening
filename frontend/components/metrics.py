import streamlit as st


def render_metrics_cards(stats: dict):
    """Render modern React/Tailwind-style KPI cards for recruitment stats."""
    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.markdown(
            f"""
            <div style="background:#ffffff; border-radius:12px; padding:18px 20px; border:1px solid #e2e8f0; box-shadow:0 1px 3px rgba(0,0,0,0.03); transition:all 0.2s ease;">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <span style="color:#64748b; font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:0.05em;">Total Uploaded</span>
                    <span style="background:#f1f5f9; padding:4px 8px; border-radius:6px; font-size:14px;">📁</span>
                </div>
                <div style="font-size:28px; font-weight:800; color:#0f172a; margin-top:6px; letter-spacing:-0.02em;">{stats.get('total_uploaded', 0)}</div>
                <div style="color:#0284c7; font-size:12px; font-weight:600; margin-top:4px;">Parsed & Verified</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col2:
        shortlisted = stats.get('total_shortlisted', 0)
        st.markdown(
            f"""
            <div style="background:#ffffff; border-radius:12px; padding:18px 20px; border:1px solid #bbf7d0; box-shadow:0 1px 3px rgba(16,185,129,0.08); border-left:4px solid #10b981;">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <span style="color:#15803d; font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:0.05em;">Shortlisted</span>
                    <span style="background:#ecfdf5; padding:4px 8px; border-radius:6px; font-size:14px;">🎯</span>
                </div>
                <div style="font-size:28px; font-weight:800; color:#15803d; margin-top:6px; letter-spacing:-0.02em;">{shortlisted}</div>
                <div style="color:#16a34a; font-size:12px; font-weight:600; margin-top:4px;">Score &ge; 75% Match</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col3:
        manual = stats.get('total_manual_review', 0)
        st.markdown(
            f"""
            <div style="background:#ffffff; border-radius:12px; padding:18px 20px; border:1px solid #fde68a; box-shadow:0 1px 3px rgba(245,158,11,0.08); border-left:4px solid #f59e0b;">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <span style="color:#b45309; font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:0.05em;">Manual Review</span>
                    <span style="background:#fffbeb; padding:4px 8px; border-radius:6px; font-size:14px;">🔍</span>
                </div>
                <div style="font-size:28px; font-weight:800; color:#b45309; margin-top:6px; letter-spacing:-0.02em;">{manual}</div>
                <div style="color:#d97706; font-size:12px; font-weight:600; margin-top:4px;">50% - 74% Potential</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col4:
        rejected = stats.get('total_rejected', 0)
        st.markdown(
            f"""
            <div style="background:#ffffff; border-radius:12px; padding:18px 20px; border:1px solid #fecaca; box-shadow:0 1px 3px rgba(239,68,68,0.08); border-left:4px solid #ef4444;">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <span style="color:#b91c1c; font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:0.05em;">Rejected</span>
                    <span style="background:#fef2f2; padding:4px 8px; border-radius:6px; font-size:14px;">❌</span>
                </div>
                <div style="font-size:28px; font-weight:800; color:#b91c1c; margin-top:6px; letter-spacing:-0.02em;">{rejected}</div>
                <div style="color:#dc2626; font-size:12px; font-weight:600; margin-top:4px;">Score &lt; 50%</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col5:
        avg_score = stats.get('average_score', 0.0)
        st.markdown(
            f"""
            <div style="background:#ffffff; border-radius:12px; padding:18px 20px; border:1px solid #e2e8f0; box-shadow:0 1px 3px rgba(0,0,0,0.03);">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <span style="color:#64748b; font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:0.05em;">Avg Score</span>
                    <span style="background:#f1f5f9; padding:4px 8px; border-radius:6px; font-size:14px;">📊</span>
                </div>
                <div style="font-size:28px; font-weight:800; color:#0f172a; margin-top:6px; letter-spacing:-0.02em;">{avg_score}%</div>
                <div style="color:#6366f1; font-size:12px; font-weight:600; margin-top:4px;">Candidate Quality</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
