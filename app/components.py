"""
Streamlit UI components for the Meeting Summarizer.

Provides reusable display components for summary cards, action item tables,
and export status badges.
"""

import streamlit as st
import pandas as pd


def summary_card(summary: str) -> None:
    """
    Render the meeting summary in a styled info box.

    Args:
        summary: The meeting summary text to display.
    """
    st.subheader("📋 Meeting Summary")
    st.info(summary)


def action_items_table(items: list[dict]) -> None:
    """
    Render action items as a styled dataframe with color-coded confidence.

    Displays a table with columns for Task, Owner, Deadline, and Confidence,
    where the confidence column is color-coded.

    Args:
        items: List of action item dicts with task, owner, deadline,
               and confidence keys.
    """
    st.subheader("✅ Action Items")

    if not items:
        st.warning("No action items were extracted from this meeting.")
        return

    # Build dataframe
    df = pd.DataFrame(items)

    # Rename columns for display
    column_map = {
        "task": "Task",
        "owner": "Owner",
        "deadline": "Deadline",
        "confidence": "Confidence",
    }
    df = df.rename(columns=column_map)

    # Ensure column order
    display_columns = ["Task", "Owner", "Deadline", "Confidence"]
    for col in display_columns:
        if col not in df.columns:
            df[col] = "—"
    df = df[display_columns]

    # Style the confidence column with colors
    def _color_confidence(val):
        """Apply background color based on confidence level."""
        colors = {
            "high": "background-color: #d4edda; color: #155724",
            "medium": "background-color: #fff3cd; color: #856404",
            "low": "background-color: #f8d7da; color: #721c24",
        }
        return colors.get(val.lower() if isinstance(val, str) else "", "")

    styled_df = df.style.applymap(_color_confidence, subset=["Confidence"])

    st.dataframe(
        styled_df,
        use_container_width=True,
        hide_index=True,
    )

    # Show summary stats
    confidence_counts = df["Confidence"].str.lower().value_counts()
    cols = st.columns(3)
    with cols[0]:
        st.metric("🟢 High Confidence", confidence_counts.get("high", 0))
    with cols[1]:
        st.metric("🟡 Medium Confidence", confidence_counts.get("medium", 0))
    with cols[2]:
        st.metric("🔴 Low Confidence", confidence_counts.get("low", 0))


def export_status(results: dict) -> None:
    """
    Show success/failure badges for each export operation.

    Args:
        results: Dict of export results from the pipeline. Keys are export
                 type names, values are file paths or status strings.
    """
    st.subheader("📤 Export Results")

    if not results:
        st.info("No exports were requested.")
        return

    for export_type, result in results.items():
        if result and not str(result).startswith("failed"):
            st.success(f"✅ **{export_type.title()}**: {result}")
        else:
            st.error(f"❌ **{export_type.title()}**: {result}")
