from __future__ import annotations

from math import cos, hypot, radians, sin
from textwrap import fill
import time


from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectGui import DirectButton, DirectFrame
from direct.gui.OnscreenText import OnscreenText
from direct.showbase.ShowBase import ShowBase
from direct.task import Task
from panda3d.core import ClockObject, TextNode, WindowProperties, loadPrcFileData

from scene import ChamberScene
from settings import LEVELS


class EscapeGame(ChamberScene, ShowBase):
    def __init__(self) -> None:
        loadPrcFileData("", "win-size 1280 800")
        super().__init__(windowType="onscreen")
        window_properties = WindowProperties()
        window_properties.setTitle("Die letzte Tür")
        window_properties.setFixedSize(True)
        self.win.requestProperties(window_properties)
        self.setBackgroundColor(0.035, 0.045, 0.075, 1)
        self.disableMouse()
        self.camLens.setFov(78)
        self.camLens.setNearFar(0.1, 100)
        self.box_model = self.loader.loadModel("models/box")
        self.box_model.clearTexture()
        self.sphere_model = self.loader.loadModel("models/misc/sphere")
        self.materials = self._create_materials()
        self.stone_texture = self._create_stone_texture()
        self.crystal_geom = self._create_crystal_geometry()
        self._create_player_flashlight()

        self._start = 0.0
        self._pause = False
        self._pauseTimer = 0.0

        self.mode = "menu"
        self.level_index = 0
        self.level_root = None
        self.gate = None
        self.targets: list[tuple[str, float, float]] = []
        self.current_target: str | None = None
        self.unlocked = False
        self.entered_code = ""
        self.keys = {"forward": False, "back": False, "left": False, "right": False}
        self.player_x = 0.0
        self.player_y = -4.4
        self.yaw = 0.0
        self.pitch = 0.0
        self.mouse_warp_pending = True
        self.mouse_capture_cooldown = 0.0
        self.status_remaining = 0.0
        self.fps_elapsed = 0.0
        self.fps_frames = 0
        self.overlay = None

        self._create_hud()
        self._register_inputs()
        self._set_mode("menu")
        self.taskMgr.add(self.update, "escape-game-update")

    def _create_hud(self) -> None:
        self.hud_level = OnscreenText(
            parent=self.aspect2d,
            text="",
            pos=(-1.28, 0.91),
            scale=0.052,
            align=TextNode.ALeft,
            fg=(0.88, 0.92, 1, 1),
        )
        self.hud_objective = OnscreenText(
            parent=self.aspect2d,
            text="",
            pos=(-1.28, 0.84),
            scale=0.038,
            align=TextNode.ALeft,
            fg=(0.65, 0.72, 0.84, 1),
        )
        self.hud_prompt = OnscreenText(
            parent=self.aspect2d,
            text="",
            pos=(0, -0.82),
            scale=0.052,
            align=TextNode.ACenter,
            fg=(0.92, 0.88, 0.72, 1),
        )
        self.hud_crosshair = OnscreenText(
            parent=self.aspect2d,
            text="+",
            pos=(0, 0),
            scale=0.04,
            align=TextNode.ACenter,
            fg=(0.9, 0.94, 1, 0.9),
        )
        self.hud_status = OnscreenText(
            parent=self.aspect2d,
            text="",
            pos=(0, -0.69),
            scale=0.045,
            align=TextNode.ACenter,
            fg=(0.55, 0.95, 0.75, 1),
        )
        self.fps_text = OnscreenText(
            parent=self.aspect2d,
            text="",
            pos=(1.28, 0.91),
            scale=0.035,
            align=TextNode.ARight,
            fg=(0.55, 0.65, 0.78, 1),
        )

    def _register_inputs(self) -> None:
        for key, action in (
            ("w", "forward"),
            ("s", "back"),
            ("a", "left"),
            ("d", "right"),
        ):
            self.accept(key, self._set_key, [action, True])
            self.accept(f"{key}-up", self._set_key, [action, False])

        self.accept("e", self._interact)
        self.accept("escape", self._handle_escape)
        self.accept("enter", self._submit_code)
        self.accept("backspace", self._remove_digit)
        for digit in "0123456789":
            self.accept(digit, self._append_digit, [digit])

    def _set_key(self, action: str, value: bool) -> None:
        self.keys[action] = value

    def _set_mouse_capture(self, captured: bool) -> None:
        properties = WindowProperties()
        properties.setCursorHidden(captured)
        properties.setMouseMode(WindowProperties.M_absolute)
        self.win.requestProperties(properties)
        if captured:
            self.mouse_warp_pending = True
            self.mouse_capture_cooldown = 0.35
            self._center_mouse()
        else:
            self.mouse_capture_cooldown = 0.0
            self._reset_keys()

    def _center_mouse(self) -> None:
        properties = self.win.getProperties()
        self.win.movePointer(
            0,
            properties.getXSize() // 2,
            properties.getYSize() // 2,
        )

    def _reset_keys(self) -> None:
        for action in self.keys:
            self.keys[action] = False

    def _set_mode(self, mode: str) -> None:
        self.mode = mode
        if self.overlay is not None:
            self.overlay.destroy()
            self.overlay = None

        playing = mode == "playing"
        for widget in (
            self.hud_level,
            self.hud_objective,
            self.hud_prompt,
            self.hud_crosshair,
            self.hud_status,
            self.fps_text,
        ):
            widget.show() if playing else widget.hide()
        self._set_mouse_capture(playing)
        self._set_flashlight_enabled(self.level_root is not None and mode != "menu")

        if playing and self._pause:
            self._pause = False
            self._start += time.time() - self._pauseTimer

        if mode == "menu":
            self._show_menu()
        elif mode == "controls":
            self._show_controls()
        elif mode == "pause":
            self._show_pause()
        elif mode == "clue":
            self._show_clue()
        elif mode == "keypad":
            self._show_keypad()
        elif mode == "victory":
            self._show_victory()

    def _make_overlay(self, title: str, subtitle: str = "") -> DirectFrame:
        self.overlay = DirectFrame(
            parent=self.aspect2d,
            frameColor=(0.015, 0.02, 0.04, 0.72),
            frameSize=(-2, 2, -1, 1),
        )
        panel = DirectFrame(
            parent=self.overlay,
            frameColor=(0.035, 0.055, 0.09, 0.98),
            frameSize=(-0.74, 0.74, -0.55, 0.55),
        )
        OnscreenText(
            parent=panel,
            text=title,
            pos=(0, 0.32),
            scale=0.09,
            align=TextNode.ACenter,
            fg=(0.88, 0.93, 1, 1),
        )
        if subtitle:
            OnscreenText(
                parent=panel,
                text=subtitle,
                pos=(0, 0.20),
                scale=0.042,
                align=TextNode.ACenter,
                fg=(0.65, 0.73, 0.86, 1),
            )
        return panel

    @staticmethod

    def _make_button(
        parent,
        label: str,
        x: float,
        z: float,
        command,
        *,
        width: float = 0.88,
        height: float = 0.105,
        text_scale: float = 0.052,
    ) -> DirectButton:
        return DirectButton(
            parent=parent,
            text=label,
            text_scale=text_scale,
            text_fg=(0.91, 0.94, 0.99, 1),
            text_align=TextNode.ACenter,
            pos=(x, 0, z),
            scale=1,
            frameSize=(-width / 2, width / 2, -height / 2, height / 2),
            frameColor=(0.09, 0.15, 0.23, 1),
            relief=DGG.FLAT,
            command=command,
        )

    def _show_menu(self) -> None:
        panel = self._make_overlay(
            "DIE LETZTE TÜR",
            "Un jeux d'évasion en 3D dans la chambre de cristal\nFinde den Ausgang: Löse Rätsel und entkomme aus dem Labyrinth.",
        )
        self._make_button(panel, "Spiel starten / Lancer le jeu", 0, 0.02, self.start_game)
        self._make_button(panel, "Steuerung / Commande", 0, -0.13, lambda: self._set_mode("controls"))
        self._make_button(panel, "Beenden / Terminer", 0, -0.28, self.userExit)

    def _show_controls(self) -> None:
        panel = self._make_overlay("STEUERUNG")
        OnscreenText(
            parent=panel,
            text="WASD  Bewegen\nMaus   Umschauen\nE  Hinweis lesen, Schloss bedienen\nEsc  Mettre en pause ou fermer la fenêtre",
            pos=(0, 0.08),
            scale=0.047,
            align=TextNode.ACenter,
            fg=(0.78, 0.84, 0.93, 1),
        )
        self._make_button(panel, "Zurück / Retour", 0, -0.31, lambda: self._set_mode("menu"))

    def _show_pause(self) -> None:
        panel = self._make_overlay("PAUSE")
        self._pause = True
        self._pauseTimer = time.time()
        self._make_button(panel, "Weiterspielen / Continuer à jouer", 0, 0.02, lambda: self._set_mode("playing"))
        self._make_button(panel, "Hauptmenü / Menu principal", 0, -0.13, self.return_to_menu)

    def _show_clue(self) -> None:
        panel = self._make_overlay("HINWEIS / INDICE")
        OnscreenText(
            parent=panel,
            text=fill(LEVELS[self.level_index].clue, width=38),
            pos=(0, 0.06),
            scale=0.05,
            align=TextNode.ACenter,
            fg=(0.8, 0.86, 0.95, 1),
        )
        self._make_button(panel, "Weiter / Continuer", 0, -0.31, lambda: self._set_mode("playing"))

    def _show_keypad(self) -> None:
        panel = self._make_overlay("ZAHLENSCHLOSS")
        self.code_text = OnscreenText(
            parent=panel,
            text="···",
            pos=(0, 0.19),
            scale=0.075,
            align=TextNode.ACenter,
            fg=(0.48, 0.92, 0.74, 1),
        )
        for number in range(1, 10):
            column = (number - 1) % 3
            row = (number - 1) // 3
            self._make_button(
                panel,
                str(number),
                (column - 1) * 0.25,
                0.035 - row * 0.12,
                lambda value=str(number): self._append_digit(value),
                width=0.20,
                height=0.09,
                text_scale=0.047,
            )
        for label, x, command in (
            ("DEL", -0.25, self._remove_digit),
            ("0", 0, lambda: self._append_digit("0")),
            ("OK", 0.25, self._submit_code),
        ):
            self._make_button(
                panel,
                label,
                x,
                -0.34,
                command,
                width=0.20,
                height=0.09,
                text_scale=0.042,
            )
        self.keypad_message = OnscreenText(
            parent=panel,
            text="",
            pos=(0, -0.46),
            scale=0.034,
            align=TextNode.ACenter,
            fg=(0.96, 0.55, 0.48, 1),
        )

    def _show_victory(self) -> None:
        panel = self._make_overlay("DU BIST ENTKOMMEN")
        OnscreenText(
            parent=panel,
            text="Tu as surmonté toutes les salles.\n Time: {:.1f} secondes".format(time.time() - self._start),
            pos=(0, 0.12),
            scale=0.05,
            align=TextNode.ACenter,
            fg=(0.72, 0.91, 0.82, 1),
        )
        self._make_button(panel, "Noch einmal spielen", 0, -0.05, self.start_game)
        self._make_button(panel, "Menu principal", 0, -0.20, self.return_to_menu)

    def start_game(self) -> None:
        self.level_index = 0
        self._load_level()
        self._set_mode("playing")
        self._start = time.time()

    def return_to_menu(self) -> None:
        self._start = 0.0
        self._clear_level()
        self._set_mode("menu")
        self._start = 0.0

    def _append_digit(self, digit: str) -> None:
        if self.mode != "keypad" or len(self.entered_code) >= 3:
            return
        self.entered_code += digit
        self._update_code_text()

    def _remove_digit(self) -> None:
        if self.mode != "keypad":
            return
        self.entered_code = self.entered_code[:-1]
        self._update_code_text()

    def _update_code_text(self) -> None:
        self.code_text.setText(self.entered_code.ljust(3, "·"))
        self.keypad_message.setText("")

    def _submit_code(self) -> None:
        if self.mode != "keypad":
            return
        if self.entered_code == LEVELS[self.level_index].code:
            self.unlocked = True
            if self.gate is not None:
                self.gate.hide()
            self._set_mode("playing")
            self._show_status("Schloss geöffnet. Geh zur Ausgangstür.", 3)
        else:
            self.entered_code = ""
            self.code_text.setText("···")
            self.keypad_message.setText("Falscher Code. Réessaie.")

    def _show_status(self, message: str, duration: float = 2.5) -> None:
        self.hud_status.setText(message)
        self.status_remaining = duration

    def _interact(self) -> None:
        if self.mode != "playing" or self.current_target is None:
            return
        if self.current_target == "clue":
            self._set_mode("clue")
        elif self.current_target == "keypad":
            self.entered_code = ""
            self._set_mode("keypad")
            self._update_code_text()
        elif self.current_target == "exit":
            if not self.unlocked:
                self._show_status("Die Tür ist verschlossen. Trouve l'indique.", 3)
                return
            if self.level_index + 1 < len(LEVELS):
                self.level_index += 1
                self._load_level()
                self._set_mode("playing")
                self._show_status("Der Irrgarten beginnt. Suis les signes sur les murs.", 3)
            else:
                self.level_index += 1
                self._set_mode("victory")

    def _handle_escape(self) -> None:
        if self.mode == "playing":
            self._set_mode("pause")
        elif self.mode == "pause":
            self._set_mode("playing")
        elif self.mode in {"clue", "keypad"}:
            self._set_mode("playing")
        elif self.mode == "controls":
            self._set_mode("menu")

    def update(self, _task: Task) -> int:
        dt = min(ClockObject.getGlobalClock().getDt(), 0.05)
        self.fps_elapsed += dt
        self.fps_frames += 1
        if self.fps_elapsed >= 0.5:
            fps = self.fps_frames / self.fps_elapsed
            self.fps_text.setText(f"{fps:.0f} FPS\n Time: {int(time.time() - self._start)} s")
            self.fps_elapsed = 0
            self.fps_frames = 0

        if self.mode != "playing":
            return Task.cont

        if self.mouseWatcherNode.hasMouse():
            mouse_delta = self.mouseWatcherNode.getMouse()
            self._center_mouse()
            if self.mouse_warp_pending or self.mouse_capture_cooldown > 0:
                self.mouse_warp_pending = False
            else:
                width = max(1, self.win.getXSize())
                height = max(1, self.win.getYSize())
                if abs(mouse_delta.x) > 4 / width:
                    self.yaw = (self.yaw - mouse_delta.x * 110) % 360
                if abs(mouse_delta.y) > 4 / height:
                    self.pitch = max(-75, min(75, self.pitch + mouse_delta.y * 85))
        self.mouse_capture_cooldown = max(0, self.mouse_capture_cooldown - dt)

        forward = float(self.keys["forward"]) - float(self.keys["back"])
        strafe = float(self.keys["right"]) - float(self.keys["left"])
        magnitude = hypot(forward, strafe)
        if magnitude:
            forward /= magnitude
            strafe /= magnitude
            angle = radians(self.yaw)
            move_x = (-sin(angle) * forward + cos(angle) * strafe) * 4.2 * dt
            move_y = (cos(angle) * forward + sin(angle) * strafe) * 4.2 * dt
            next_x = self.player_x + move_x
            next_y = self.player_y + move_y
            if not self._blocked(next_x, self.player_y):
                self.player_x = next_x
            if not self._blocked(self.player_x, next_y):
                self.player_y = next_y

        self.camera.setPos(self.player_x, self.player_y, 1.65)
        self.camera.setHpr(self.yaw, self.pitch, 0)
        self._update_player_flashlight()
        nearest: tuple[str, float] | None = None
        for kind, x, y in self.targets:
            distance = hypot(self.player_x - x, self.player_y - y)
            if distance < 2.25 and (nearest is None or distance < nearest[1]):
                nearest = (kind, distance)
        self.current_target = nearest[0] if nearest else None
        prompts = {
            "clue": "[E] Hinweis lesen / Lire la remarque",
            "keypad": "[E] Zahlenschloss bedienen / Utiliser la serrure à code",
            "exit": "[E] Tür öffnen / Ouvrir la porte",
        }
        self.hud_prompt.setText(prompts.get(self.current_target, ""))
        if self.status_remaining > 0:
            self.status_remaining -= dt
            if self.status_remaining <= 0:
                self.hud_status.setText("")
        return Task.cont
