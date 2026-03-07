import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from runtime.engine import OpenClawEngine


def print_menu():
    print("\nOpenClaw CLI")
    print("1) list missions")
    print("2) run mission")
    print("3) show current mode")
    print("4) request mode change")
    print("5) exit")


def _prompt_non_empty(message: str) -> str:
    while True:
        value = input(message).strip()
        if value:
            return value
        print("Input is required. Please try again.")


def main():
    engine = OpenClawEngine(ROOT)
    while True:
        print_menu()
        choice = input("Select option: ").strip()

        if choice == "1":
            for m in engine.list_missions():
                print(f"- {m['id']}: {m['description']}")
        elif choice == "2":
            mission_id = input("Mission id: ").strip()
            missions = engine.list_missions()
            if not missions:
                print("No missions found in bootstrap.")
            for mission in missions:
                print(f"- {mission['id']}: {mission['description']}")
        elif choice == "2":
            mission_id = _prompt_non_empty("Mission id: ")
            print(engine.run_mission(mission_id))
        elif choice == "3":
            print(f"Current mode: {engine.get_mode()}")
        elif choice == "4":
            target = input("Target mode (production/developer): ").strip().lower()
            phrase = ""
            if target == "developer":
                phrase = input("Enter Chairman approval phrase: ").strip()
            target = _prompt_non_empty("Target mode (production/developer): ").lower()
            if target not in {"production", "developer"}:
                print("Unknown mode. Valid options: production, developer")
                continue
            phrase = ""
            if target == "developer":
                phrase = _prompt_non_empty("Enter Chairman approval phrase: ")
            print(engine.request_mode_change(target, phrase))
        elif choice == "5":
            print("Goodbye")
            break
        else:
            print("Invalid option")


if __name__ == "__main__":
    main()
