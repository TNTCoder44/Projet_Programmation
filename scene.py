from __future__ import annotations

from math import cos, hypot, sin
from random import Random

from panda3d.core import (
    AmbientLight,
    Fog,
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    Material,
    PerspectiveLens,
    PNMImage,
    PointLight,
    Spotlight,
    Texture,
    TextureStage,
    Vec3,
)

from settings import LEVELS


class ChamberScene:
    @staticmethod

    def _rgb(values: tuple[int, int, int]) -> tuple[float, float, float, float]:
        return values[0] / 255, values[1] / 255, values[2] / 255, 1

    @staticmethod

    def _create_materials() -> dict[str, Material]:
        materials: dict[str, Material] = {}
        specifications = {
            "stone": ((0.30, 0.34, 0.43, 1), (0.78, 0.82, 0.9, 1), (0.13, 0.16, 0.22, 1), 18, (0, 0, 0, 1)),
            "floor": ((0.26, 0.3, 0.38, 1), (0.66, 0.72, 0.82, 1), (0.24, 0.28, 0.36, 1), 30, (0, 0, 0, 1)),
            "metal": ((0.22, 0.27, 0.37, 1), (0.66, 0.73, 0.85, 1), (0.56, 0.63, 0.76, 1), 54, (0, 0, 0, 1)),
            "gold": ((0.38, 0.25, 0.1, 1), (0.9, 0.62, 0.26, 1), (0.68, 0.48, 0.26, 1), 56, (0.025, 0.012, 0, 1)),
            "crystal": ((0.3, 0.34, 0.4, 1), (0.78, 0.84, 0.92, 1), (0.72, 0.8, 0.92, 1), 62, (0.01, 0.015, 0.025, 1)),
            "glow": ((0.18, 0.4, 0.55, 1), (0.55, 0.84, 1, 1), (0.45, 0.68, 0.86, 1), 38, (0, 0, 0, 1)),
            "warm_glow": ((0.8, 0.48, 0.16, 1), (1, 0.76, 0.38, 1), (1, 0.88, 0.62, 1), 24, (0.72, 0.38, 0.08, 1)),
        }
        for name, (ambient, diffuse, specular, shininess, emission) in specifications.items():
            material = Material(name)
            material.setAmbient(ambient)
            material.setDiffuse(diffuse)
            material.setSpecular(specular)
            material.setShininess(shininess)
            material.setEmission(emission)
            materials[name] = material
        return materials

    @staticmethod

    def _create_stone_texture() -> Texture:
        image = PNMImage(128, 128, 3)
        rng = Random(23)
        for y in range(128):
            for x in range(128):
                tile_index = (x // 32 + y // 32) % 2
                grain = rng.uniform(-0.035, 0.035)
                base = 0.24 + tile_index * 0.025 + grain
                if x % 32 < 1 or y % 32 < 1:
                    base *= 0.48
                image.setXel(x, y, base * 0.78, base * 0.88, base)

        texture = Texture("deep-blue-cut-stone")
        texture.load(image)
        texture.setWrapU(Texture.WMRepeat)
        texture.setWrapV(Texture.WMRepeat)
        texture.setMinfilter(Texture.FTLinear)
        texture.setMagfilter(Texture.FTLinear)
        return texture

    @staticmethod

    def _create_crystal_geometry() -> GeomNode:
        vertex_data = GeomVertexData(
            "faceted-crystal",
            GeomVertexFormat.getV3n3c4(),
            Geom.UHStatic,
        )
        vertices = GeomVertexWriter(vertex_data, "vertex")
        normals = GeomVertexWriter(vertex_data, "normal")
        colors = GeomVertexWriter(vertex_data, "color")
        triangles = GeomTriangles(Geom.UHStatic)
        sides = 8
        rings = [
            [
                Vec3(radius * cos(2 * 3.14159265 * i / sides),
                     radius * sin(2 * 3.14159265 * i / sides), z)
                for i in range(sides)
            ]
            for z, radius in ((0.22, 0.29), (1.4, 0.42), (1.72, 0.23))
        ]
        bottom = Vec3(0, 0, 0)
        top = Vec3(0, 0, 2.08)
        face_index = 0

        def add_face(first: Vec3, second: Vec3, third: Vec3) -> None:
            nonlocal face_index
            center_x = (first.x + second.x + third.x) / 3
            center_y = (first.y + second.y + third.y) / 3
            normal = (second - first).cross(third - first)
            if normal.x * center_x + normal.y * center_y < 0:
                second, third = third, second
                normal = (second - first).cross(third - first)
            normal.normalize()
            shade = (0.9, 0.94, 1.0, 1.0) if face_index % 3 else (0.68, 0.76, 0.88, 1.0)
            start = vertices.getWriteRow()
            for point in (first, second, third):
                vertices.addData3f(point.x, point.y, point.z)
                normals.addData3f(normal.x, normal.y, normal.z)
                colors.addData4f(*shade)
            triangles.addVertices(start, start + 1, start + 2)
            face_index += 1

        for index in range(sides):
            next_index = (index + 1) % sides
            add_face(bottom, rings[0][index], rings[0][next_index])
            add_face(rings[0][index], rings[1][index], rings[1][next_index])
            add_face(rings[0][index], rings[1][next_index], rings[0][next_index])
            add_face(rings[1][index], rings[2][index], rings[2][next_index])
            add_face(rings[1][index], rings[2][next_index], rings[1][next_index])
            add_face(rings[2][index], top, rings[2][next_index])

        geometry = Geom(vertex_data)
        geometry.addPrimitive(triangles)
        node = GeomNode("faceted-crystal")
        node.addGeom(geometry)
        return node

    def _clear_level(self) -> None:
        if self.level_root is not None:
            self.level_root.removeNode()
            self.level_root = None
        self.gate = None
        self.targets.clear()
        self.current_target = None
        self.maze_wall_rects: list[tuple[float, float, float, float]] = []
        self.maze_obstacle_rects: list[tuple[float, float, float, float]] = []
        self.maze_passages: set[frozenset[tuple[int, int]]] = set()
        self.maze_route: tuple[tuple[int, int], ...] = ()

    def _create_chamber_lighting(self) -> None:
        maze_lighting = self.level_index >= 1
        ambient = AmbientLight("chamber-fill")
        ambient.setColor(
            (0.09, 0.1, 0.11, 1) if maze_lighting else (0.06, 0.07, 0.09, 1)
        )
        ambient_path = self.level_root.attachNewNode(ambient)
        self.level_root.setLight(ambient_path)

        lamp = Spotlight("ceiling-lamp")
        lamp.setColor((1, 0.84, 0.62, 1))
        lamp.setAttenuation(
            Vec3(1, 0.025, 0.004) if maze_lighting else Vec3(1, 0.035, 0.006)
        )
        lamp.setExponent(2)
        lens = PerspectiveLens()
        lens.setFov(122)
        lens.setNearFar(0.1, 24)
        lamp.setLens(lens)
        self.ceiling_light = self.level_root.attachNewNode(lamp)
        lamp_y = 0 if maze_lighting else -5.75
        self.ceiling_light.setPos(0, lamp_y, 4.35)
        self.ceiling_light.lookAt(0, lamp_y, 0)
        self.level_root.setLight(self.ceiling_light)

        haze = Fog("chamber-atmosphere")
        haze.setColor(0.025, 0.035, 0.075)
        haze.setLinearRange(15, 46)
        self.level_root.setFog(haze)

    def _create_player_flashlight(self) -> None:
        flashlight = Spotlight("player-flashlight")
        flashlight.setColor((1, 0.94, 0.8, 1))
        flashlight.setAttenuation(Vec3(1, 0.055, 0.009))
        flashlight.setExponent(8)
        lens = PerspectiveLens()
        lens.setFov(96)
        lens.setNearFar(0.15, 22)
        flashlight.setLens(lens)
        self.flashlight_path = self.render.attachNewNode(flashlight)

        spill = Spotlight("player-flashlight-spill")
        spill.setColor((0.12, 0.11, 0.09, 1))
        spill.setAttenuation(Vec3(1, 0.055, 0.009))
        spill.setExponent(2)
        spill_lens = PerspectiveLens()
        spill_lens.setFov(140)
        spill_lens.setNearFar(0.15, 22)
        spill.setLens(spill_lens)
        self.flashlight_spill_path = self.render.attachNewNode(spill)

        self.flashlight_model = self.camera.attachNewNode("held-flashlight")
        self._box(
            self.flashlight_model,
            (0.36, 1.37, -0.42),
            (0.045, 0.3, 0.045),
            (0.18, 0.23, 0.32, 1),
            material="metal",
        )
        self._box(
            self.flashlight_model,
            (0.36, 1.55, -0.42),
            (0.1, 0.12, 0.1),
            (0.55, 0.39, 0.19, 1),
            material="gold",
        )
        self._sphere(
            self.flashlight_model,
            (0.36, 1.62, -0.42),
            (0.035, 0.025, 0.035),
            (1, 0.9, 0.68, 1),
            material="warm_glow",
            emissive=True,
        )
        self.flashlight_model.setLightOff(1)
        self.flashlight_model.hide()

    def _update_player_flashlight(self) -> None:
        for light in (self.flashlight_path, self.flashlight_spill_path):
            light.setPos(self.camera, 0.1, 0.1, -0.18)
            light.setHpr(self.camera, 0, 0, 0)

    def _set_flashlight_enabled(self, enabled: bool) -> None:
        if enabled:
            self.flashlight_model.show()
            if self.level_root is not None:
                self.level_root.setLight(self.flashlight_path)
                self.level_root.setLight(self.flashlight_spill_path)
        else:
            self.flashlight_model.hide()
            if self.level_root is not None:
                self.level_root.clearLight(self.flashlight_path)
                self.level_root.clearLight(self.flashlight_spill_path)

    def _box(
        self,
        parent,
        center: tuple[float, float, float],
        dimensions: tuple[float, float, float],
        rgba: tuple[float, float, float, float],
        *,
        material: str = "stone",
        textured: bool = False,
    ):
        node = self.box_model.copyTo(parent)
        width, depth, height = dimensions
        node.setPos(
            center[0] - width / 2,
            center[1] - depth / 2,
            center[2] - height / 2,
        )
        node.setScale(width, depth, height)
        node.setColor(*rgba)
        node.setTextureOff(1)
        node.setMaterial(self.materials[material], 1)
        if textured:
            node.setTexture(self.stone_texture, 1)
            node.setTexScale(
                TextureStage.getDefault(),
                max(width, depth) * 0.25,
                max(depth, height) * 0.25,
            )
        return node

    def _sphere(
        self,
        parent,
        position: tuple[float, float, float],
        scale: tuple[float, float, float],
        rgba: tuple[float, float, float, float],
        *,
        material: str = "glow",
        emissive: bool = False,
    ):
        node = self.sphere_model.copyTo(parent)
        node.setPos(*position)
        node.setScale(*scale)
        node.setColor(*rgba)
        node.setMaterial(self.materials[material], 1)
        if emissive:
            node.setLightOff(1)
        return node

    def _crystal(
        self,
        parent,
        position: tuple[float, float, float],
        scale: float,
        rgba: tuple[float, float, float, float],
    ):
        node = parent.attachNewNode(self.crystal_geom.makeCopy())
        node.setPos(*position)
        node.setScale(scale)
        node.setColorScale(*rgba)
        node.setMaterial(self.materials["crystal"], 1)
        return node

    def _load_level(self) -> None:
        self._clear_level()
        level = LEVELS[self.level_index]
        accent = self._rgb(level.accent)
        self.level_root = self.render.attachNewNode(f"room-{self.level_index + 1}")
        self._create_chamber_lighting()
        self.unlocked = self.level_index > 0
        self.entered_code = ""
        self.player_x, self.player_y = 0.0, -4.4
        self.yaw, self.pitch = 0.0, 0.0
        self.camera.setPos(self.player_x, self.player_y, 1.65)
        self.camera.setHpr(0, 0, 0)
        self._update_player_flashlight()
        self.hud_level.setText(f"RAUM {self.level_index + 1} / {len(LEVELS)}  |  {level.name}")
        self.hud_objective.setText(level.description)
        self.hud_prompt.setText("")

        wall = (0.4, 0.47, 0.64, 1)
        self._box(
            self.level_root,
            (0, 0, -0.19),
            (12, 12, 0.38),
            (0.82, 0.88, 1, 1),
            material="floor",
            textured=True,
        )
        for x in (-6, 6):
            self._box(self.level_root, (x, 0, 2.5), (0.3, 12, 5), wall, textured=True)
        self._box(self.level_root, (0, -6, 2.5), (12, 0.3, 5), wall, textured=True)
        for x in (-4.25, 4.25):
            self._box(self.level_root, (x, 6, 2.5), (3.5, 0.3, 5), wall, textured=True)
        self._box(self.level_root, (0, 6, 4.25), (5, 0.3, 1.5), wall, textured=True)
        self._box(
            self.level_root,
            (0, 0, 5.22),
            (12, 12, 0.42),
            (0.38, 0.46, 0.66, 1),
            material="stone",
            textured=True,
        )
        lamp_y = 0 if self.level_index == 1 else -5.75
        self._box(
            self.level_root,
            (0, lamp_y, 4.94),
            (0.78, 0.64, 0.12),
            (0.35, 0.23, 0.1, 1),
            material="gold",
        )
        self._box(
            self.level_root,
            (0, lamp_y, 4.68),
            (0.08, 0.08, 0.42),
            (0.48, 0.32, 0.14, 1),
            material="gold",
        )
        self._sphere(
            self.level_root,
            (0, lamp_y, 4.3),
            (0.28, 0.28, 0.16),
            (1, 0.72, 0.34, 1),
            material="warm_glow",
            emissive=True,
        )

        if self.level_index >= 1:
            if self.level_index == 1:
                self._build_maze_level(accent, rows=5, seed=37)
            else: #TODO: ADJUST HERE
                self._build_maze_level(
                    accent,
                    rows=7,
                    seed=88,
                    extra_passages=4,
                )
            return

        for side in (-1, 1):
            x = side * 5.68
            for y in (-4.7, -1.6, 1.6, 4.7):
                self._box(
                    self.level_root,
                    (x, y, 2.48),
                    (0.48, 0.52, 4.82),
                    (0.52, 0.59, 0.76, 1),
                    material="metal",
                )
                self._box(
                    self.level_root,
                    (side * 5.39, y, 2.5),
                    (0.055, 0.08, 3.2),
                    (0.18, 0.68, 0.9, 1),
                    material="glow",
                )
            self._box(
                self.level_root,
                (side * 5.69, 0, 0.24),
                (0.58, 11.6, 0.32),
                (0.47, 0.54, 0.7, 1),
                material="metal",
            )
            self._box(
                self.level_root,
                (side * 5.69, 0, 4.65),
                (0.58, 11.6, 0.34),
                (0.47, 0.54, 0.7, 1),
                material="metal",
            )

        for y in (-4.8, -2.4, 0, 2.4, 4.8):
            self._box(
                self.level_root,
                (0, y, 0.035),
                (0.055, 0.9, 0.025),
                (0.19, 0.53, 0.72, 1),
                material="glow",
            )
        for x in (-5.25, 5.25):
            self._box(
                self.level_root,
                (x, 0, 0.035),
                (0.9, 0.055, 0.025),
                (0.19, 0.53, 0.72, 1),
                material="glow",
            )

        for side in (-1, 1):
            self._box(
                self.level_root,
                (side * 1.84, 5.72, 1.78),
                (0.2, 0.34, 3.56),
                (0.82, 0.58, 0.28, 1),
                material="gold",
            )
            self._box(
                self.level_root,
                (side * 1.61, 5.63, 1.78),
                (0.06, 0.12, 3.38),
                accent,
                material="glow",
            )
        self._box(
            self.level_root,
            (0, 5.72, 3.55),
            (3.85, 0.34, 0.22),
            (0.82, 0.58, 0.28, 1),
            material="gold",
        )
        self._box(
            self.level_root,
            (0, 5.63, 3.36),
            (3.62, 0.12, 0.055),
            accent,
            material="glow",
        )

        self.gate = self.level_root.attachNewNode("crystal-seal")
        self._box(
            self.gate,
            (0, 5.79, 1.66),
            (2.85, 0.18, 3.12),
            (0.1, 0.2, 0.35, 1),
            material="metal",
        )
        for x in (-1.12, -0.56, 0, 0.56, 1.12):
            self._box(
                self.gate,
                (x, 5.68, 1.66),
                (0.045, 0.06, 2.8),
                (0.16, 0.58, 0.86, 1),
                material="glow",
            )
        for z in (0.5, 1.65, 2.8):
            self._box(
                self.gate,
                (0, 5.67, z),
                (2.75, 0.06, 0.035),
                (0.18, 0.66, 0.92, 1),
                material="glow",
            )

        for x, crystal_color, crystal_scale in (
            (-2.25, (0.25, 0.67, 1, 1), 0.74),
            (0, (0.98, 0.24, 0.3, 1), 1.0),
            (2.25, (1, 0.65, 0.18, 1), 0.74),
        ):
            base_width = 1.25 if x == 0 else 0.96
            self._box(
                self.level_root,
                (x, 0.45, 0.16),
                (base_width + 0.26, base_width + 0.26, 0.32),
                (0.2, 0.27, 0.39, 1),
                material="metal",
            )
            self._box(
                self.level_root,
                (x, 0.45, 0.34),
                (base_width, base_width, 0.08),
                (0.83, 0.59, 0.3, 1),
                material="gold",
            )
            self._crystal(
                self.level_root,
                (x, 0.45, 0.38),
                crystal_scale,
                crystal_color,
            )
        self._box(
            self.level_root,
            (-5.7, 0, 1.75),
            (0.16, 1.72, 1.38),
            (0.78, 0.57, 0.29, 1),
            material="gold",
        )
        self._box(
            self.level_root,
            (-5.58, 0, 1.75),
            (0.12, 1.48, 1.14),
            (0.08, 0.13, 0.24, 1),
            material="metal",
        )
        self._box(
            self.level_root,
            (-5.49, 0, 1.75),
            (0.055, 0.8, 0.045),
            (0.2, 0.68, 0.96, 1),
            material="glow",
        )

        self._box(
            self.level_root,
            (2.0, 5.62, 1.45),
            (0.92, 0.2, 1.12),
            (0.73, 0.52, 0.29, 1),
            material="gold",
        )
        self._box(
            self.level_root,
            (2.0, 5.5, 1.45),
            (0.78, 0.12, 0.98),
            (0.08, 0.12, 0.2, 1),
            material="metal",
        )
        self.targets = [
            ("clue", -4.65, 0),
            ("keypad", 2.0, 4.55),
            ("exit", 0.0, 4.55),
        ]

    def _build_maze_level(
        self,
        accent: tuple[float, float, float, float],
        *,
        rows: int,
        seed: int,
        extra_passages: int = 0,
    ) -> None:
        columns = rows
        cell_size = 10 / rows
        start = (0, columns // 2)
        visited = {start}
        passages: set[frozenset[tuple[int, int]]] = set()
        stack = [start]
        rng = Random(seed)

        while stack:
            row, column = stack[-1]
            neighbors = [
                (next_row, next_column)
                for next_row, next_column in (
                    (row - 1, column),
                    (row + 1, column),
                    (row, column - 1),
                    (row, column + 1),
                )
                if 0 <= next_row < rows
                and 0 <= next_column < columns
                and (next_row, next_column) not in visited
            ]
            if not neighbors:
                stack.pop()
                continue
            rng.shuffle(neighbors)
            next_cell = neighbors[0]
            passages.add(frozenset((stack[-1], next_cell)))
            visited.add(next_cell)
            stack.append(next_cell)

        candidate_passages = [
            frozenset(((row, column), (row, column + 1)))
            for row in range(rows)
            for column in range(columns - 1)
        ]
        candidate_passages.extend(
            frozenset(((row, column), (row + 1, column)))
            for row in range(rows - 1)
            for column in range(columns)
        )
        candidate_passages = [
            edge for edge in candidate_passages if edge not in passages
        ]
        rng.shuffle(candidate_passages)
        passages.update(candidate_passages[:extra_passages])

        self.maze_wall_rects = []
        self.maze_passages = passages
        wall_color = (0.3, 0.38, 0.4, 1)

        def add_wall(
            center_x: float,
            center_y: float,
            width: float,
            depth: float,
        ) -> None:
            self.maze_wall_rects.append((center_x, center_y, width, depth))
            self._box(
                self.level_root,
                (center_x, center_y, 1.85),
                (width, depth, 3.7),
                wall_color,
                material="stone",
                textured=True,
            )
            self._box(
                self.level_root,
                (center_x, center_y, 3.62),
                (width + 0.08, depth + 0.08, 0.12),
                (accent[0] * 0.48, accent[1] * 0.48, accent[2] * 0.48, 1),
                material="gold",
            )

        wall_thickness = 0.18
        for center_x in (-5.0, 5.0):
            add_wall(center_x, 0, wall_thickness, 10)
        add_wall(0, -5.0, 10, wall_thickness)
        for center_x in (-3.05, 3.05):
            add_wall(center_x, 5.0, 3.9, wall_thickness)

        for row in range(rows):
            center_y = -5 + (row + 0.5) * cell_size
            for column in range(columns - 1):
                edge = frozenset(((row, column), (row, column + 1)))
                if edge not in passages:
                    wall_x = -5 + (column + 1) * cell_size
                    add_wall(wall_x, center_y, wall_thickness, cell_size)

        for row in range(rows - 1):
            wall_y = -5 + (row + 1) * cell_size
            for column in range(columns):
                edge = frozenset(((row, column), (row + 1, column)))
                if edge not in passages:
                    center_x = -5 + (column + 0.5) * cell_size
                    add_wall(center_x, wall_y, cell_size, wall_thickness)

        neighbors_by_cell: dict[tuple[int, int], list[tuple[int, int]]] = {
            (row, column): [] for row in range(rows) for column in range(columns)
        }
        for passage in sorted(passages, key=lambda edge: tuple(sorted(edge))):
            first, second = sorted(passage)
            neighbors_by_cell[first].append(second)
            neighbors_by_cell[second].append(first)

        goal = (rows - 1, columns // 2)
        parents = {start: None}
        queue = [start]
        for cell in queue:
            if cell == goal:
                break
            for neighbor in sorted(neighbors_by_cell[cell]):
                if neighbor not in parents:
                    parents[neighbor] = cell
                    queue.append(neighbor)
        route = []
        cell = goal
        while cell is not None:
            route.append(cell)
            cell = parents[cell]
        route.reverse()
        self.maze_route = tuple(route)
        next_row, next_column = route[1]
        if next_row > start[0]:
            self.yaw = 0
        elif next_row < start[0]:
            self.yaw = 180
        elif next_column > start[1]:
            self.yaw = 270
        else:
            self.yaw = 90
        self.camera.setHpr(self.yaw, 0, 0)
        self._update_player_flashlight()

        def cell_center(row: int, column: int) -> tuple[float, float]:
            return (
                -5 + (column + 0.5) * cell_size,
                -5 + (row + 0.5) * cell_size,
            )

        if rows == 5:
            for row, column in route[2:-1:3]:
                center_x, center_y = cell_center(row, column)
                marker_size = min(0.38, cell_size * 0.19)
                self._box(
                    self.level_root,
                    (center_x, center_y, 0.025),
                    (marker_size, marker_size, 0.035),
                    accent,
                    material="glow",
                )

        crystal_colors = (
            (0.3, 0.82, 0.72, 1),
            (0.65, 0.48, 0.92, 1),
            (0.96, 0.62, 0.28, 1),
        )
        dead_ends = [
            cell
            for cell, neighbors in neighbors_by_cell.items()
            if len(neighbors) == 1 and cell not in {start, goal}
        ]
        light_count = min(4, len(dead_ends))
        lighted_dead_ends = (
            {
                dead_ends[index * (len(dead_ends) - 1) // (light_count - 1)]
                for index in range(light_count)
            }
            if light_count > 1
            else set(dead_ends[:1])
        )
        decoration_scale = 1.0 if rows == 5 else 0.5
        for index, (row, column) in enumerate(dead_ends):
            center_x, center_y = cell_center(row, column)
            color = crystal_colors[index % len(crystal_colors)]
            pedestal_size = 0.72 * decoration_scale
            crystal_scale = 0.42 * decoration_scale
            self.maze_obstacle_rects.append(
                (center_x, center_y, pedestal_size, pedestal_size)
            )
            self._box(
                self.level_root,
                (center_x, center_y, 0.13),
                (pedestal_size, pedestal_size, 0.26 * decoration_scale),
                (0.23, 0.3, 0.34, 1),
                material="metal",
            )
            self._crystal(
                self.level_root,
                (center_x, center_y, 0.26 * decoration_scale),
                crystal_scale,
                color,
            )
            self._crystal(
                self.level_root,
                (
                    center_x - 0.27 * decoration_scale,
                    center_y - 0.08 * decoration_scale,
                    0.27 * decoration_scale,
                ),
                0.2 * decoration_scale,
                accent,
            )
            if (row, column) in lighted_dead_ends:
                crystal_light = PointLight(f"maze-crystal-light-{index}")
                crystal_light.setColor(
                    (color[0] * 0.16, color[1] * 0.16, color[2] * 0.16, 1)
                )
                crystal_light.setAttenuation(Vec3(1, 0.16, 0.08))
                crystal_light_path = self.level_root.attachNewNode(crystal_light)
                crystal_light_path.setPos(
                    center_x,
                    center_y,
                    0.45 * decoration_scale + 0.2,
                )
                self.level_root.setLight(crystal_light_path)

        if rows == 5:
            sign_cells = route[1:-1:4]
        else:
            route_cells = set(route)
            sign_cells = [
                (row, column)
                for row in range(rows)
                for column in range(columns)
                if (row, column) not in route_cells
            ]
            rng.shuffle(sign_cells)
            sign_cells = sign_cells[:8]
        for row, column in sign_cells:
            center_x, center_y = cell_center(row, column)
            self._box(
                self.level_root,
                (center_x, center_y, 3.1),
                (min(0.62, cell_size * 0.48), 0.28, 1.05),
                (0.22, 0.32, 0.32, 1),
                material="stone",
            )
            self._box(
                self.level_root,
                (center_x, center_y - 0.16, 3.05),
                (min(0.34, cell_size * 0.26), 0.05, 0.68),
                accent,
                material="gold",
            )

        for side in (-1, 1):
            self._box(
                self.level_root,
                (side * 1.24, 5.72, 1.78),
                (0.18, 0.34, 3.56),
                (0.32, 0.42, 0.39, 1),
                material="stone",
            )
            self._box(
                self.level_root,
                (side * 1.24, 5.63, 3.58),
                (0.32, 0.5, 0.16),
                accent,
                material="gold",
            )
        self.targets = [("exit", 0.0, 4.55)]

    def _blocked(self, x: float, y: float) -> bool:
        if self.level_index >= 1:
            if abs(x) > 5.35 or y < -5.35 or y > 5.35:
                return True
            player_radius = 0.34
            for rectangles in (self.maze_wall_rects, self.maze_obstacle_rects):
                if any(
                    abs(x - center_x) < width / 2 + player_radius
                    and abs(y - center_y) < depth / 2 + player_radius
                    for center_x, center_y, width, depth in rectangles
                ):
                    return True
            return False
        if abs(x) > 5.35 or y < -5.35 or y > 5.35:
            return True
        if not self.unlocked and y > 5.05 and abs(x) < 1.65:
            return True
        for crystal_x in (-2.25, 0, 2.25):
            if hypot(x - crystal_x, y - 0.45) < 0.62:
                return True
        return False
