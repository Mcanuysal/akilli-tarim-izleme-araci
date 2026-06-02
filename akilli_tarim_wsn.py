# -*- coding: utf-8 -*-
"""
Akilli Hassas Tarim Izleme Sistemi - WSN tabanli Pygame simulasyonu.

Simulasyon; tarla icindeki sensor dugumlerini, LoRa gateway'i, yildiz/mesh
topolojisini, deep sleep enerji tasarrufunu ve otomatik sulama kararlarini
gorsellestirir.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

import pygame


WIDTH, HEIGHT = 1180, 720
FIELD = pygame.Rect(24, 24, 835, 672)
PANEL = pygame.Rect(885, 24, 270, 672)
FPS = 60

BG = (10, 16, 20)
FIELD_BG = (42, 74, 45)
PLOT_A = (55, 96, 55)
PLOT_B = (48, 86, 50)
GRID = (78, 120, 72)
TEXT = (235, 242, 232)
MUTED = (153, 172, 151)
GREEN = (84, 214, 127)
YELLOW = (246, 194, 84)
RED = (240, 88, 88)
BLUE = (72, 171, 255)
CYAN = (98, 224, 221)
PURPLE = (176, 137, 255)
ORANGE = (245, 142, 68)

MOISTURE_LIMIT = 35.0
GATEWAY_POS = (805, 83)


@dataclass
class Packet:
    source_id: int
    path: list[tuple[float, float]]
    progress: float = 0.0
    color: tuple[int, int, int] = CYAN


@dataclass
class SensorNode:
    node_id: int
    x: float
    y: float
    battery: float = field(default_factory=lambda: random.uniform(72, 100))
    moisture: float = field(default_factory=lambda: random.uniform(28, 72))
    temperature: float = field(default_factory=lambda: random.uniform(20, 32))
    sleeping: bool = False
    sleep_timer: int = field(default_factory=lambda: random.randint(15, 120))
    send_timer: int = field(default_factory=lambda: random.randint(20, 180))
    last_sent: int = 0
    irrigation_timer: int = 0
    selected: bool = False

    def update_environment(self, rain: float, heat: float) -> None:
        dry_rate = 0.006 + heat * 0.004
        self.moisture = max(4.0, self.moisture - dry_rate + rain * 0.02)
        self.temperature += random.uniform(-0.035, 0.035) + heat * 0.002
        self.temperature = max(15.0, min(42.0, self.temperature))

        if self.irrigation_timer > 0:
            self.irrigation_timer -= 1
            self.moisture = min(92.0, self.moisture + 0.10)

    def update_power(self, deep_sleep: bool) -> None:
        if deep_sleep:
            self.sleep_timer -= 1
            if self.sleep_timer <= 0:
                self.sleeping = not self.sleeping
                self.sleep_timer = random.randint(80, 180) if self.sleeping else random.randint(25, 70)
        else:
            self.sleeping = False

        drain = 0.00055 if self.sleeping else 0.0032
        if self.irrigation_timer > 0:
            drain += 0.001
        self.battery = max(0.0, self.battery - drain)

    def wants_to_send(self) -> bool:
        self.send_timer -= 1
        if self.send_timer <= 0 and not self.sleeping and self.battery > 2:
            self.send_timer = random.randint(145, 250)
            self.last_sent = 42
            return True
        self.last_sent = max(0, self.last_sent - 1)
        return False

    def needs_water(self) -> bool:
        return self.moisture < MOISTURE_LIMIT and self.battery > 1


class SmartFarmWSN:
    def __init__(self) -> None:
        self.nodes = self.create_nodes()
        self.topology = "MESH"
        self.deep_sleep = True
        self.auto_irrigation = True
        self.packets: list[Packet] = []
        self.total_packets = 0
        self.delivered_packets = 0
        self.water_saved = 0.0
        self.rain = 0.0
        self.heat = 0.5
        self.selected_index = 0
        self.nodes[self.selected_index].selected = True

    @staticmethod
    def create_nodes() -> list[SensorNode]:
        positions = [
            (95, 110), (225, 105), (365, 115), (520, 105), (675, 125),
            (120, 260), (270, 255), (425, 260), (585, 255), (745, 270),
            (95, 420), (235, 430), (385, 420), (545, 430), (710, 420),
            (145, 585), (330, 585), (520, 585), (720, 585),
        ]
        return [SensorNode(i + 1, x, y) for i, (x, y) in enumerate(positions)]

    def update(self) -> None:
        self.rain = max(0.0, self.rain - 0.002)
        if random.random() < 0.0014:
            self.rain = random.uniform(0.4, 1.0)
        self.heat = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 9000)

        for node in self.nodes:
            node.update_environment(self.rain, self.heat)
            node.update_power(self.deep_sleep)

            if self.auto_irrigation and node.needs_water():
                node.irrigation_timer = max(node.irrigation_timer, 170)
                self.water_saved += 0.003

            if node.wants_to_send():
                self.send_packet(node)

        self.update_packets()

    def send_packet(self, node: SensorNode) -> None:
        self.total_packets += 1
        if self.topology == "STAR":
            path = [(node.x, node.y), GATEWAY_POS]
        else:
            relay = self.nearest_relay(node)
            if relay and self.distance(node, relay) < 230 and self.distance_gateway(relay) < self.distance_gateway(node):
                path = [(node.x, node.y), (relay.x, relay.y), GATEWAY_POS]
            else:
                path = [(node.x, node.y), GATEWAY_POS]
        color = RED if node.moisture < MOISTURE_LIMIT else CYAN
        self.packets.append(Packet(node.node_id, path, color=color))

    def nearest_relay(self, node: SensorNode) -> SensorNode | None:
        candidates = [n for n in self.nodes if n is not node and not n.sleeping and n.battery > 8]
        if not candidates:
            return None
        return min(candidates, key=lambda other: self.distance(node, other) + self.distance_gateway(other) * 0.35)

    @staticmethod
    def distance(a: SensorNode, b: SensorNode) -> float:
        return math.dist((a.x, a.y), (b.x, b.y))

    @staticmethod
    def distance_gateway(node: SensorNode) -> float:
        return math.dist((node.x, node.y), GATEWAY_POS)

    def update_packets(self) -> None:
        active: list[Packet] = []
        for packet in self.packets:
            packet.progress += 0.018
            if packet.progress >= 1:
                self.delivered_packets += 1
            else:
                active.append(packet)
        self.packets = active[-70:]

    def selected_node(self) -> SensorNode:
        return self.nodes[self.selected_index]

    def select_next(self, direction: int) -> None:
        self.nodes[self.selected_index].selected = False
        self.selected_index = (self.selected_index + direction) % len(self.nodes)
        self.nodes[self.selected_index].selected = True

    def reset(self) -> None:
        current_topology = self.topology
        self.__init__()
        self.topology = current_topology


def draw_field(screen: pygame.Surface, farm: SmartFarmWSN) -> None:
    pygame.draw.rect(screen, FIELD_BG, FIELD, border_radius=10)
    for row in range(4):
        for col in range(5):
            rect = pygame.Rect(FIELD.x + 18 + col * 160, FIELD.y + 22 + row * 156, 135, 120)
            pygame.draw.rect(screen, PLOT_A if (row + col) % 2 == 0 else PLOT_B, rect, border_radius=8)
            pygame.draw.rect(screen, (36, 65, 38), rect, 1, border_radius=8)

    for x in range(FIELD.left + 40, FIELD.right, 80):
        pygame.draw.line(screen, GRID, (x, FIELD.top + 12), (x, FIELD.bottom - 12), 1)
    for y in range(FIELD.top + 40, FIELD.bottom, 80):
        pygame.draw.line(screen, GRID, (FIELD.left + 12, y), (FIELD.right - 12, y), 1)

    for node in farm.nodes:
        if node.irrigation_timer > 0:
            radius = int(24 + 6 * math.sin(pygame.time.get_ticks() / 120))
            pygame.draw.circle(screen, (68, 154, 255), (int(node.x), int(node.y)), radius, 2)
            pygame.draw.circle(screen, (50, 115, 170), (int(node.x), int(node.y)), 8)

    pygame.draw.circle(screen, BLUE, GATEWAY_POS, 20)
    pygame.draw.circle(screen, (18, 32, 43), GATEWAY_POS, 20, 3)
    pygame.draw.line(screen, TEXT, (GATEWAY_POS[0], GATEWAY_POS[1] - 28), (GATEWAY_POS[0], GATEWAY_POS[1] - 56), 3)
    pygame.draw.circle(screen, CYAN, (GATEWAY_POS[0], GATEWAY_POS[1] - 60), 5)

    draw_links(screen, farm)
    for packet in farm.packets:
        draw_packet(screen, packet)
    for node in farm.nodes:
        draw_node(screen, node)

    pygame.draw.rect(screen, (93, 126, 83), FIELD, 2, border_radius=10)


def draw_links(screen: pygame.Surface, farm: SmartFarmWSN) -> None:
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    if farm.topology == "STAR":
        for node in farm.nodes:
            color = (80, 180, 255, 48) if not node.sleeping else (80, 180, 255, 18)
            pygame.draw.line(overlay, color, (node.x, node.y), GATEWAY_POS, 1)
    else:
        for node in farm.nodes:
            relay = farm.nearest_relay(node)
            if relay:
                pygame.draw.line(overlay, (115, 226, 170, 48), (node.x, node.y), (relay.x, relay.y), 1)
        for node in farm.nodes:
            if farm.distance_gateway(node) < 270:
                pygame.draw.line(overlay, (80, 180, 255, 38), (node.x, node.y), GATEWAY_POS, 1)
    screen.blit(overlay, (0, 0))


def draw_packet(screen: pygame.Surface, packet: Packet) -> None:
    path = packet.path
    if len(path) < 2:
        return
    segment_count = len(path) - 1
    scaled = packet.progress * segment_count
    index = min(segment_count - 1, int(scaled))
    local_t = scaled - index
    start, end = path[index], path[index + 1]
    x = start[0] + (end[0] - start[0]) * local_t
    y = start[1] + (end[1] - start[1]) * local_t
    pygame.draw.circle(screen, packet.color, (int(x), int(y)), 5)
    pygame.draw.circle(screen, (255, 255, 255), (int(x), int(y)), 2)


def draw_node(screen: pygame.Surface, node: SensorNode) -> None:
    if node.sleeping:
        color = (91, 102, 98)
    elif node.moisture < MOISTURE_LIMIT:
        color = RED
    elif node.battery < 18:
        color = YELLOW
    else:
        color = GREEN

    radius = 14 if node.selected else 11
    pygame.draw.circle(screen, (15, 24, 19), (int(node.x), int(node.y)), radius + 5)
    pygame.draw.circle(screen, color, (int(node.x), int(node.y)), radius)
    pygame.draw.circle(screen, TEXT, (int(node.x), int(node.y)), radius, 2 if node.selected else 1)
    if node.last_sent > 0:
        pygame.draw.circle(screen, CYAN, (int(node.x), int(node.y)), radius + 9, 2)


def draw_text(screen: pygame.Surface, font: pygame.font.Font, text: str, x: int, y: int, color=TEXT) -> None:
    screen.blit(font.render(text, True, color), (x, y))


def progress_bar(screen: pygame.Surface, x: int, y: int, w: int, h: int, value: float, color) -> None:
    pygame.draw.rect(screen, (27, 37, 36), (x, y, w, h), border_radius=5)
    pygame.draw.rect(screen, color, (x, y, int(w * max(0, min(100, value)) / 100), h), border_radius=5)
    pygame.draw.rect(screen, (77, 95, 89), (x, y, w, h), 1, border_radius=5)


def draw_panel(screen: pygame.Surface, title: pygame.font.Font, font: pygame.font.Font, farm: SmartFarmWSN) -> None:
    pygame.draw.rect(screen, (16, 24, 27), PANEL, border_radius=10)
    pygame.draw.rect(screen, (72, 91, 89), PANEL, 1, border_radius=10)

    draw_text(screen, title, "Akilli Tarim WSN", PANEL.x + 20, PANEL.y + 22)
    draw_text(screen, font, "LoRa + sensor dugumleri", PANEL.x + 20, PANEL.y + 56, MUTED)

    avg_moisture = sum(n.moisture for n in farm.nodes) / len(farm.nodes)
    avg_battery = sum(n.battery for n in farm.nodes) / len(farm.nodes)
    sleeping = sum(1 for n in farm.nodes if n.sleeping)
    dry = sum(1 for n in farm.nodes if n.moisture < MOISTURE_LIMIT)
    delivery = 100 * farm.delivered_packets / farm.total_packets if farm.total_packets else 100.0

    y = 105
    rows = [
        ("Topoloji", farm.topology, CYAN if farm.topology == "MESH" else BLUE),
        ("Deep sleep", "ACIK" if farm.deep_sleep else "KAPALI", GREEN if farm.deep_sleep else YELLOW),
        ("Uyuyan dugum", f"{sleeping}/{len(farm.nodes)}", MUTED),
        ("Kuru bolge", str(dry), RED if dry else GREEN),
        ("Paket basari", f"%{delivery:.1f}", GREEN if delivery > 85 else YELLOW),
        ("Su tasarrufu", f"{farm.water_saved:.1f} L", BLUE),
        ("Yagmur", f"%{farm.rain * 100:.0f}", CYAN if farm.rain else MUTED),
    ]
    for label, value, color in rows:
        draw_text(screen, font, label, PANEL.x + 20, y, MUTED)
        draw_text(screen, font, value, PANEL.x + 145, y, color)
        y += 31

    y += 12
    draw_text(screen, font, "Ortalama nem", PANEL.x + 20, y, MUTED)
    progress_bar(screen, PANEL.x + 20, y + 24, 220, 13, avg_moisture, GREEN if avg_moisture >= MOISTURE_LIMIT else RED)
    y += 55
    draw_text(screen, font, "Ortalama pil", PANEL.x + 20, y, MUTED)
    progress_bar(screen, PANEL.x + 20, y + 24, 220, 13, avg_battery, GREEN if avg_battery > 25 else RED)

    selected = farm.selected_node()
    y += 68
    draw_text(screen, font, f"Secili dugum: #{selected.node_id}", PANEL.x + 20, y, TEXT)
    details = [
        ("Toprak nemi", f"%{selected.moisture:.1f}"),
        ("Sicaklik", f"{selected.temperature:.1f} C"),
        ("Pil", f"%{selected.battery:.1f}"),
        ("Durum", "UYKU" if selected.sleeping else "AKTIF"),
    ]
    for label, value in details:
        y += 27
        draw_text(screen, font, label, PANEL.x + 20, y, MUTED)
        draw_text(screen, font, value, PANEL.x + 145, y, TEXT)

    y += 45
    draw_text(screen, font, "Kontroller", PANEL.x + 20, y, TEXT)
    controls = [
        "T: STAR / MESH",
        "D: deep sleep",
        "I: otomatik sulama",
        "TAB: dugum sec",
        "R: sifirla",
        "ESC: cikis",
    ]
    for item in controls:
        y += 25
        draw_text(screen, font, item, PANEL.x + 20, y, MUTED)


def main() -> None:
    pygame.init()
    pygame.display.set_caption("Akilli Hassas Tarim Izleme Sistemi - WSN")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    title = pygame.font.SysFont("Segoe UI", 25, bold=True)
    font = pygame.font.SysFont("Segoe UI", 17)
    farm = SmartFarmWSN()
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_t:
                    farm.topology = "STAR" if farm.topology == "MESH" else "MESH"
                elif event.key == pygame.K_d:
                    farm.deep_sleep = not farm.deep_sleep
                elif event.key == pygame.K_i:
                    farm.auto_irrigation = not farm.auto_irrigation
                elif event.key == pygame.K_TAB:
                    farm.select_next(1)
                elif event.key == pygame.K_r:
                    farm.reset()

        farm.update()
        screen.fill(BG)
        draw_field(screen, farm)
        draw_panel(screen, title, font, farm)
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
