"""Interview Coach page: AI questions from your resume and job, then STAR feedback on your answers."""

import streamlit as st

from components.report_downloads import render_report_downloads
from components.ui import ai_unavailable, need_profile, page_header, section, usage_caption
from services import activity, ai_service
from services.interview_coach import STAR_PARTS, evaluate_answer, generate_questions, interview_report, quick_star_check
from utils import app_state

Q_KEY, A_KEY, F_KEY, I_KEY = "rz_iv_questions", "rz_iv_answers", "rz_iv_feedback", "rz_iv_index"


def _move(step: int) -> None:
    questions = st.session_state.get(Q_KEY, [])
    st.session_state[I_KEY] = max(0, min(len(questions) - 1, st.session_state.get(I_KEY, 0) + step))


def render() -> None:
    page_header("Interview Coach", "Practise answers", "Questions from your resume and target job, then feedback "
                "on each answer with the STAR method.", highlight="with a coach")
    profile = need_profile("iv_go_builder")
    if profile is None:
        return
    no_ai = ai_unavailable("Question writing and STAR feedback")
    job = app_state.target_job()
    if not no_ai:
        col1, col2 = st.columns([2, 1], vertical_alignment="bottom")
        use_job = col1.checkbox("Use my target job description", key="iv_use_job", value=bool(job["description"]),
                                disabled=not job["description"])
        count = col2.number_input("How many questions?", 3, 12, 8, key="iv_count")
        if st.button("🎤 Write my practice questions", key="iv_generate", type="primary", width="stretch"):
            with st.spinner("Gemini is writing questions from your resume..."):
                try:
                    st.session_state[Q_KEY] = generate_questions(profile, job["description"] if use_job else "", count)
                    st.session_state[A_KEY], st.session_state[F_KEY], st.session_state[I_KEY] = {}, {}, 0
                    activity.log("🎤", "Generated interview questions")
                except ai_service.AIServiceError as error:
                    st.error(str(error))
        usage_caption()

    questions = st.session_state.get(Q_KEY, [])
    if not questions:
        section("⭐", "The STAR method", "Situation: where and when. Task: your goal or role. Action: what YOU did. "
                "Result: the real outcome or what you learned.")
        st.text_area("Practise without AI: type an answer to 'Tell me about a project you are proud of.'",
                     key="iv_free_answer", height=160)
        if st.session_state.get("iv_free_answer", "").strip():
            check = quick_star_check(st.session_state["iv_free_answer"])
            st.markdown(" ".join(f"{'✅' if ok else '⬜'} {part.title()}" for part, ok in check["found"].items()))
            for tip in check["missing_tips"]:
                st.write(f"- {tip}")
            st.caption("Quick rule-based check (no AI). It looks for typical STAR words.")
        return

    answers, feedback = st.session_state.setdefault(A_KEY, {}), st.session_state.setdefault(F_KEY, {})
    index = min(st.session_state.get(I_KEY, 0), len(questions) - 1)
    question = questions[index]
    progress_slot = st.empty()  # filled at the end, so it counts feedback given in this run too
    st.markdown(f'<div class="rz-question"><span class="rz-q-type">{question["type"]}</span>'
                f'<div class="rz-q-num">Question {index + 1} of {len(questions)}</div></div>', unsafe_allow_html=True)
    st.markdown(f"#### {question['question']}")
    if question["tip"]:
        st.caption(f"Tip: {question['tip']}")
    key = f"iv_answer_{index}"
    st.session_state.setdefault(key, answers.get(index, ""))
    answer = st.text_area("Your answer", key=key, height=180, max_chars=3000)
    col1, col2, col3 = st.columns(3)
    col1.button("⬅️ Previous", key="iv_prev", on_click=_move, args=(-1,), disabled=index == 0, width="stretch")
    get_feedback = col2.button("⭐ Get STAR feedback", key="iv_feedback", type="primary", width="stretch",
                               disabled=no_ai)
    col3.button("Next ➡️", key="iv_next", on_click=_move, args=(1,), disabled=index >= len(questions) - 1,
                width="stretch")
    if get_feedback:
        answers[index] = answer
        with st.spinner("The coach is reading your answer..."):
            try:
                feedback[index] = evaluate_answer(profile, question["question"], answer)
                activity.log("⭐", "Got STAR feedback on an answer")
            except (ai_service.AIServiceError, ValueError) as error:
                st.error(str(error))
    done = sum(1 for i in range(len(questions)) if feedback.get(i))
    progress_slot.progress(done / len(questions), text=f"{done} of {len(questions)} answered with feedback")
    result = feedback.get(index)
    if result:
        cols = st.columns(4)
        for col, part in zip(cols, STAR_PARTS):
            col.metric(part.title(), f"{result['scores'][part]}/10")
        st.write(result["summary"])
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**What worked**")
            for s in result["strengths"]:
                st.write(f"- {s}")
        with c2:
            st.markdown("**To improve**")
            for s in result["improvements"]:
                st.write(f"- {s}")
        if result["improved_answer"]:
            with st.expander("💡 Improved sample answer (uses only your facts)", expanded=True):
                st.write(result["improved_answer"])
                st.caption("Replace any [add your real result here] with something true, or leave it out.")
        if result["removed"]:
            st.caption(f"{len(result['removed'])} sentence(s) were removed from the sample answer by the fact check.")
    render_report_downloads(interview_report(questions, answers, feedback, profile["career"]["target_role"]),
                            "iv_report")
