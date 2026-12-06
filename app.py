
import pandas as pd
import streamlit as st

from pathlib import Path

from src.review_data import (
    load_review_data,
    filter_applications
)

from src.decision_store import DecisionStore

# --------------------------------------------------
# Page configuration
# --------------------------------------------------

st.set_page_config(
    page_title="Brasswork AI | Staff Review",
    page_icon="🛠️",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"

DATABASE_PATH = OUTPUT_DIR / "review.db"
DECISIONS_PATH = OUTPUT_DIR / "decisions.csv"

DECISION_LABELS = {
    "book_induction": "Book induction",
    "ask_more_information": "Ask more information",
    "decline": "Decline"
}

SOURCE_LABELS = {
    "llm": "Hosted LLM",
    "offline": "Offline draft",
    "offline_fallback": "Offline fallback"
}

# --------------------------------------------------
# Load application data
# --------------------------------------------------

try:

    records = load_review_data(
        DATA_DIR,
        OUTPUT_DIR
    )

    store = DecisionStore(DATABASE_PATH)

except (FileNotFoundError, ValueError) as error:

    st.error(f"Unable to load review data: {error}")

    st.code(
        "python pipeline.py --input data "
        "--output output --offline"
    )

    st.stop()

current_ids = {
    record["application_id"]
    for record in records
}

latest_decisions = {
    decision["application_id"]: decision
    for decision in store.get_all_latest_decisions()
    if decision["application_id"] in current_ids
}

# --------------------------------------------------
# Helper functions
# --------------------------------------------------

def display_value(value):
    """Display missing values consistently."""

    if value is None or value == "":
        return "Not provided"

    return str(value)

def show_text_list(items):
    """Display a list of untrusted text safely."""

    if not items:
        st.caption("None")
        return

    for item in items:
        st.text(f"• {item}")

def get_application_label(record):
    """Build a readable application selector label."""

    app_id = record["application_id"]

    name = record["application"].get(
        "applicant", {}
    ).get("name", "Unknown")

    status = (
        "Reviewed"
        if app_id in latest_decisions
        else "Pending"
    )

    return f"{app_id} | {name} | {status}"

# --------------------------------------------------
# Dashboard header
# --------------------------------------------------

st.title("🛠️ Brasswork AI")

st.caption(
    "Makerspace Application Review Portal"
)

st.info(
    "AI drafts, a person decides. "
    "Generated drafts are advisory only. "
    "All final decisions must be made by staff."
)

if "success_message" in st.session_state:

    st.success(
        st.session_state.pop("success_message")
    )

# --------------------------------------------------
# Dashboard statistics
# --------------------------------------------------

total_applications = len(records)

reviewed_count = len(latest_decisions)

pending_count = (
    total_applications - reviewed_count
)

llm_count = sum(
    record["draft"]["drafted_by"] == "llm"
    for record in records
)

fallback_count = sum(
    record["draft"]["drafted_by"] == "offline_fallback"
    for record in records
)

flagged_count = sum(
    record["draft"]["needs_review"]
    for record in records
)

col1, col2, col3, col4, col5, col6 = st.columns(6)

col1.metric("Applications", total_applications)

col2.metric("Reviewed", reviewed_count)

col3.metric("Pending", pending_count)

col4.metric("LLM drafts", llm_count)

col5.metric("Fallback drafts", fallback_count)

col6.metric("Flagged drafts", flagged_count)

progress = (
    reviewed_count / total_applications
    if total_applications
    else 0
)

st.progress(progress)

st.caption(
    f"Human review progress: {progress:.1%}"
)

st.divider()

# --------------------------------------------------
# Sidebar filters
# --------------------------------------------------

st.sidebar.header("Application filters")

search = st.sidebar.text_input(
    "Search by application ID or name"
)

available_areas = sorted({
    area
    for record in records
    for area in record["application"].get(
        "requested_areas", []
    )
    if isinstance(area, str)
})

available_tags = sorted({
    tag
    for record in records
    for tag in record["draft"]["tags"]
})

selected_area = st.sidebar.selectbox(
    "Requested area",
    ["All areas"] + available_areas
)

selected_tag = st.sidebar.selectbox(
    "Draft tag",
    ["All tags"] + available_tags
)

selected_status = st.sidebar.selectbox(
    "Human review status",
    ["All", "Pending", "Reviewed"]
)

selected_source = st.sidebar.selectbox(
    "Draft source",
    [
        "All sources",
        "llm",
        "offline",
        "offline_fallback"
    ],
    format_func=lambda value: SOURCE_LABELS.get(
        value, value
    )
)

needs_review_only = st.sidebar.checkbox(
    "Only show flagged drafts"
)

filtered_records = filter_applications(
    records=records,
    decisions=latest_decisions,
    search=search,
    area=(
        None
        if selected_area == "All areas"
        else selected_area
    ),
    tag=(
        None
        if selected_tag == "All tags"
        else selected_tag
    ),
    status=selected_status.lower(),
    needs_review_only=needs_review_only,
    draft_source=(
        None
        if selected_source == "All sources"
        else selected_source
    )
)

st.sidebar.caption(
    f"Showing {len(filtered_records)} "
    f"of {total_applications} applications"
)

# --------------------------------------------------
# CSV export
# --------------------------------------------------

st.sidebar.divider()

st.sidebar.header("Export decisions")

st.sidebar.caption(
    "Export the latest recorded human decision "
    "for each reviewed application."
)

if st.sidebar.button(
    "Generate decisions.csv",
    use_container_width=True
):

    try:

        export_path = store.export_decisions(
            DECISIONS_PATH
        )

        st.sidebar.success(
            "Decisions exported successfully."
        )

    except (OSError, ValueError) as error:

        st.sidebar.error(str(error))

if DECISIONS_PATH.exists():

    st.sidebar.download_button(
        label="Download decisions.csv",
        data=DECISIONS_PATH.read_bytes(),
        file_name="decisions.csv",
        mime="text/csv",
        use_container_width=True
    )

# --------------------------------------------------
# Application queue
# --------------------------------------------------

st.subheader("Application queue")

if not filtered_records:

    st.warning(
        "No applications match the selected filters."
    )

    st.stop()

queue_rows = []

for record in filtered_records:

    app_id = record["application_id"]

    application = record["application"]

    draft = record["draft"]

    decision = latest_decisions.get(app_id)

    queue_rows.append({
        "Application ID": app_id,

        "Applicant": application.get(
            "applicant", {}
        ).get("name", "Unknown"),

        "Requested areas": ", ".join(
            str(area)
            for area in application.get(
                "requested_areas", []
            )
        ),

        "Tags": ", ".join(draft["tags"]),

        "Draft source": SOURCE_LABELS.get(
            draft["drafted_by"],
            draft["drafted_by"]
        ),

        "Flagged": (
            "Yes" if draft["needs_review"] else "No"
        ),

        "Human decision": (
            DECISION_LABELS[decision["decision"]]
            if decision
            else "Pending"
        )
    })

st.dataframe(
    pd.DataFrame(queue_rows),
    use_container_width=True,
    hide_index=True,
    height=300
)

# --------------------------------------------------
# Select application
# --------------------------------------------------

record_map = {
    record["application_id"]: record
    for record in filtered_records
}

selected_id = st.selectbox(
    "Select an application to review",
    options=list(record_map),
    format_func=lambda app_id: get_application_label(
        record_map[app_id]
    )
)

record = record_map[selected_id]

application = record["application"]

draft = record["draft"]

rule_results = record["rule_results"]

applicant = application.get("applicant", {})

latest = latest_decisions.get(selected_id)

st.divider()

st.header(f"Application {selected_id}")

st.text(
    display_value(applicant.get("name"))
)

if latest:

    st.success(
        "Current human decision: "
        + DECISION_LABELS[latest["decision"]]
    )

else:

    st.info("Awaiting human decision")

# --------------------------------------------------
# Review tabs
# --------------------------------------------------

original_tab, rules_tab, draft_tab, history_tab = st.tabs([
    "Original application",
    "Rule checks",
    "AI-generated draft",
    "Decision history"
])

# --------------------------------------------------
# Original application
# --------------------------------------------------

with original_tab:

    st.subheader("Applicant information")

    left, right = st.columns(2)

    with left:

        st.caption("Name")
        st.text(
            display_value(applicant.get("name"))
        )

        st.caption("Email")
        st.text(
            display_value(applicant.get("email"))
        )

        st.caption("Phone")
        st.text(
            display_value(applicant.get("phone"))
        )

    with right:

        st.caption("Date of birth")
        st.text(
            display_value(
                applicant.get("date_of_birth")
            )
        )

        st.caption("Submitted at")
        st.text(
            display_value(
                application.get("submitted_at")
            )
        )

        st.caption("Submission channel")
        st.text(
            display_value(
                application.get("channel")
            )
        )

    st.subheader("Requested areas")

    show_text_list(
        application.get("requested_areas", [])
    )

    st.subheader("Experience")

    st.text(
        display_value(application.get("experience"))
    )

    st.subheader("Project idea")

    st.text(
        display_value(
            application.get("project_idea")
        )
    )

    st.subheader("Availability")

    st.json(
        application.get("availability")
    )

    st.subheader("Previous inductions")

    st.json(
        application.get("inductions")
    )

    with st.expander("Guardian information"):

        guardian = application.get("guardian")

        if guardian:
            st.json(guardian)
        else:
            st.caption("No guardian information provided.")

    with st.expander("Emergency contact"):

        st.json(
            application.get("emergency_contact")
        )

    with st.expander("View complete original JSON"):

        st.json(application)

# --------------------------------------------------
# Deterministic rule checks
# --------------------------------------------------

with rules_tab:

    st.subheader("Deterministic rule results")

    st.caption(
        "These results are calculated by Python "
        "using the supplied makerspace rules. "
        "They are not generated by the LLM."
    )

    passed = sum(
        row["result"] == "pass"
        for row in rule_results
    )

    failed = sum(
        row["result"] == "fail"
        for row in rule_results
    )

    unclear = sum(
        row["result"] == "unclear"
        for row in rule_results
    )

    c1, c2, c3 = st.columns(3)

    c1.metric("Passed", passed)

    c2.metric("Failed", failed)

    c3.metric("Unclear", unclear)

    rule_df = pd.DataFrame(rule_results)

    if not rule_df.empty:

        rule_df = rule_df[
            ["area_id", "check", "result", "detail"]
        ]

        def highlight_result(value):

            colors = {
                "pass": "color: #16a34a; font-weight: bold",
                "fail": "color: #dc2626; font-weight: bold",
                "unclear": "color: #d97706; font-weight: bold"
            }

            return colors.get(value, "")

        styled_rules = rule_df.style.map(
            highlight_result,
            subset=["result"]
        )

        st.dataframe(
            styled_rules,
            use_container_width=True,
            hide_index=True
        )

    if failed or unclear:

        st.warning(
            "Some rule checks require staff attention. "
            "Review the details before recording a decision."
        )

# --------------------------------------------------
# AI-generated draft
# --------------------------------------------------

with draft_tab:

    st.subheader("Generated advisory draft")

    st.warning(
        "This draft is not a decision, approval, "
        "booking or authorization."
    )

    c1, c2 = st.columns(2)

    with c1:

        st.caption("Draft source")

        st.text(
            SOURCE_LABELS.get(
                draft["drafted_by"],
                draft["drafted_by"]
            )
        )

    with c2:

        st.caption("Model")

        st.text(
            draft["model"] or "Not applicable"
        )

    if draft["drafted_by"] == "offline_fallback":

        st.info(
            "Hosted drafting was unsuccessful. "
            "This draft was generated using the "
            "deterministic offline fallback."
        )

    st.subheader("Summary")

    st.text(draft["summary"])

    st.subheader("Identified tags")

    show_text_list(draft["tags"])

    st.subheader("Suggested areas")

    if draft["suggested_areas"]:

        st.dataframe(
            pd.DataFrame(
                draft["suggested_areas"]
            ),
            hide_index=True,
            use_container_width=True
        )

    else:

        st.caption("No suggested areas")

    st.subheader("Supporting evidence")

    if draft["evidence"]:

        for evidence in draft["evidence"]:

            with st.container(border=True):

                st.caption(
                    f"Source field: {evidence['field']}"
                )

                st.text(evidence["quote"])

    else:

        st.caption("No supporting evidence")

    st.subheader("Questions for staff")

    show_text_list(
        draft["questions_for_staff"]
    )

    st.subheader("Additional review flags")

    if draft["needs_review"]:

        st.warning(
            "This draft contains additional "
            "review flags."
        )

        show_text_list(
            draft["review_reasons"]
        )

    else:

        st.info(
            "No additional draft flags. "
            "Human review is still required."
        )

    with st.expander("View complete draft JSON"):

        st.json(draft)

# --------------------------------------------------
# Decision history
# --------------------------------------------------

with history_tab:

    st.subheader("Human decision audit history")

    history = store.get_decision_history(
        selected_id
    )

    if not history:

        st.info(
            "No human decisions have been recorded."
        )

    else:

        history_rows = []

        for item in history:

            history_rows.append({
                "Revision": item["id"],

                "Decision": DECISION_LABELS[
                    item["decision"]
                ],

                "Reason": item["reason"],

                "Reviewer": item["reviewer"],

                "Recorded at (UTC)": item["decided_at"]
            })

        st.dataframe(
            pd.DataFrame(history_rows),
            hide_index=True,
            use_container_width=True
        )

        st.caption(
            "Every saved decision creates a new "
            "history record. Earlier decisions "
            "are preserved."
        )

# --------------------------------------------------
# Human decision form
# --------------------------------------------------

st.divider()

st.header("Human decision")

st.caption(
    "Record a decision after reviewing the "
    "original application, deterministic checks "
    "and generated draft."
)

if latest:

    st.info(
        "A previous decision exists. Saving a new "
        "decision will create another history record."
    )

with st.form(
    key=f"decision_form_{selected_id}",
    clear_on_submit=True
):

    reviewer = st.text_input(
        "Reviewer name"
    )

    selected_decision = st.radio(
        "Select your decision",
        options=list(DECISION_LABELS),
        format_func=lambda value: DECISION_LABELS[value],
        index=None
    )

    reason = st.text_area(
        "Decision reason",
        placeholder=(
            "Explain the reasoning behind "
            "your decision..."
        )
    )

    confirmed = st.checkbox(
        "I confirm that this is my own human "
        "decision after reviewing the application."
    )

    submitted = st.form_submit_button(
        "Save human decision",
        type="primary"
    )

    if submitted:

        if not selected_decision:

            st.error(
                "Please select a decision."
            )

        elif not confirmed:

            st.error(
                "Please confirm your human decision."
            )

        else:

            try:

                store.record_decision(
                    application_id=selected_id,
                    decision=selected_decision,
                    reason=reason,
                    reviewer=reviewer
                )

                # Remove an outdated export so staff
                # must generate a fresh CSV.
                DECISIONS_PATH.unlink(
                    missing_ok=True
                )

                st.session_state["success_message"] = (
                    f"Human decision saved for {selected_id}."
                )

                st.rerun()

            except ValueError as error:

                st.error(str(error))

# --------------------------------------------------
# Footer
# --------------------------------------------------

st.divider()

st.caption(
    "Brasswork AI | Human-in-the-loop application "
    "review | AI drafts, a person decides."
)