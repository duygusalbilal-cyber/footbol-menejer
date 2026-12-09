import tkinter as tk
from fm27.app_controller import FM27GameController
from fm27.panels import SectionPanelRenderer
from fm27.ui_shell import FM27MainWindow


def create_app(json_path=None, save_dir=None):
    root = tk.Tk()
    controller = FM27GameController(json_path=json_path, save_dir=save_dir)
    window = FM27MainWindow(
        root,
        club_name=controller.user_club.name,
        season=controller.season,
        week=controller.current_week,
    )
    window.panel_info.pack_forget()
    renderer = SectionPanelRenderer(
        parent=window.panel_body,
        controller=controller,
        on_state_change=lambda: window.update_header(
            controller.user_club.name,
            controller.season,
            controller.current_week,
        ),
        on_navigate=lambda key: window.select_section(key),
    )

    def handle_section_change(section_key: str) -> None:
        renderer.render(section_key)
        window.update_header(controller.user_club.name, controller.season, controller.current_week)

    window.on_section_change = handle_section_change
    handle_section_change(window.active_key)
    return root, controller, window


def main() -> None:
    root, _, _ = create_app()
    root.mainloop()


if __name__ == "__main__":
    main()
