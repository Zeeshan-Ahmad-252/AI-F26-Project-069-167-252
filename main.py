from act import export_markdown_plan, mark_topic_progress, render_terminal_plan
from decide import plan_revision_schedule
from perceive import ask_daily_hours, get_pending_topics, load_syllabus


def run_agent(csv_path: str = "syllabus.csv", md_path: str = "daily_study_plan.md") -> None:
    full_df = load_syllabus(csv_path)
    available_hours = ask_daily_hours()

    while True:
        pending_df = get_pending_topics(full_df)
        plan_result = plan_revision_schedule(pending_df, available_hours)

        render_terminal_plan(plan_result, available_hours)
        saved_file = export_markdown_plan(plan_result, available_hours, md_path)
        print(f"Markdown report saved to: {saved_file}")

        choice = input(
            "\nActions: [U]pdate topic progress | [H] Change today's hours | [Q]uit: "
        ).strip().upper()

        if choice == "U":
            full_df = mark_topic_progress(full_df, csv_path)
        elif choice == "H":
            available_hours = ask_daily_hours()
        elif choice == "Q":
            print("Exiting Smart Study Planner Agent. Best of luck with your exams!")
            break
        else:
            print("Invalid choice. Please enter U, H, or Q.")


if __name__ == "__main__":
    run_agent()