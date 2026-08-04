import os
import random
import sys
import select
from collections import deque

try:
    import termios
    import tty
except ImportError:
    termios = None
    tty = None

# =====================================================================
# ⚙️ Configuration
# =====================================================================
# ล็อค Seed เพื่อให้สุ่มสนามออกมาได้หน้าตาเหมือนเดิมทุกครั้งที่รัน
# (หากวันตรวจคะแนน อาจารย์สามารถเปลี่ยนเลข 2026 เป็นเลขอื่นเพื่อจัดสอบ Unseen Maze ได้)
MAZE_SEED = 2026 

# =====================================================================
# 🏛️ คลาสระบบจำลองสนาม (Maze Simulator 30x30)
# (นักศึกษาห้ามแก้ไขส่วนนี้)
# =====================================================================
class MazeSimulator30x30:
    def __init__(self, size=30, min_steps=30, seed=None):
        self.size = size
        self.min_steps = min_steps
        self.cell_scale_cm = 16  # 1 ช่อง = 16 เซนติเมตร
        
        if seed is not None:
            random.seed(seed)
            
        # สร้างสนามตามเงื่อนไข (ขอบสนาม, มีทางออก, ระยะทางอย่างน้อย 30 ก้าว)
        self.maze, self.start_pos, self.cheese_pos, self.shortest_path_len = self.generate_valid_maze()
        
        self.mouse_pos = tuple(self.start_pos)
        self.was_collision = False
        self.step_count = 0
        self.max_steps = 1500  # ขีดจำกัดก้าวสูงสุด

    def generate_valid_maze(self):
        """ สุ่มสร้างเขาวงกตขนาด 30x30 โดยจุดเริ่ม/จุดจบอยู่ที่ขอบ และห่างกันอย่างน้อย 30 ก้าว """
        while True:
            # 1 = กำแพง, 0 = ทางเดิน
            maze = [[1 for _ in range(self.size)] for _ in range(self.size)]
            
            # เจาะสุ่มพื้นที่ภายในสนาม
            for r in range(1, self.size - 1):
                for c in range(1, self.size - 1):
                    if random.random() > 0.38:
                        maze[r][c] = 0
            
            # สุ่มจุดเริ่มและจุดจบให้อยู่ขอบสนามคนละฝั่ง
            edges = [0, 1, 2, 3] # 0:บน, 1:ล่าง, 2:ซ้าย, 3:ขวา
            start_edge = random.choice(edges)
            end_edge = random.choice([e for e in edges if e != start_edge])
            
            def get_edge_pos(edge):
                if edge == 0: return (0, random.randint(1, self.size - 2))
                if edge == 1: return (self.size - 1, random.randint(1, self.size - 2))
                if edge == 2: return (random.randint(1, self.size - 2), 0)
                if edge == 3: return (random.randint(1, self.size - 2), self.size - 1)

            start = get_edge_pos(start_edge)
            cheese = get_edge_pos(end_edge)
            
            maze[start[0]][start[1]] = 0
            maze[cheese[0]][cheese[1]] = 0

            # ตรวจสอบหาเส้นทางสั้นที่สุดด้วย BFS
            path_len = self.find_shortest_path(maze, start, cheese)
            if path_len >= self.min_steps:
                return maze, start, cheese, path_len

    def find_shortest_path(self, maze, start, end):
        queue = deque([(start[0], start[1], 0)])
        visited = {start}
        while queue:
            r, c, dist = queue.popleft()
            if (r, c) == end:
                return dist
            for dr, dc in [(-1,0), (1,0), (0,-1), (0,1)]:
                nr, nc = r + dr, c + dc
                if (0 <= nr < self.size) and (0 <= nc < self.size):
                    if maze[nr][nc] == 0 and (nr, nc) not in visited:
                        visited.add((nr, nc))
                        queue.append((nr, nc, dist + 1))
        return -1

    def print_maze(self):
        """ แสดงผลภาพสนามเขาวงกตออกทางหน้าจอ Console """
        output = []
        for r in range(self.size):
            row_str = ""
            for c in range(self.size):
                if (r, c) == self.mouse_pos:
                    row_str += " M "  # หนู (Mouse)
                elif (r, c) == self.cheese_pos:
                    row_str += " 🧀"  # ชีส (Goal)
                elif self.maze[r][c] == 1:
                    row_str += "███"  # กำแพง (Wall)
                else:
                    row_str += " . "  # ทางเดิน (Path)
            output.append(row_str)
        print("\n".join(output), flush=True)
        print(f"📍 ตำแหน่งหนู: {tuple(self.mouse_pos)} | ก้าวที่: {self.step_count}", flush=True)

    def run_simulation(self, mouse_algo):
        print("==================================================")
        print(f"🎬 เริ่มต้นการทดสอบสนามขนาด {self.size}x{self.size} ช่อง (สเกล 1 ช่อง = {self.cell_scale_cm} cm)")
        print(f"📏 ระยะทางที่สั้นที่สุดที่เป็นไปได้สำหรับด่านนี้: {self.shortest_path_len} ก้าว")
        print("==================================================")
        
        print("\n[🗺️ แผนที่เขาวงกตเริ่มต้น]")
        self.print_maze()
        
        try:
            while self.mouse_pos != self.cheese_pos and self.step_count < self.max_steps:
                # 1. คำนวณระยะขจัด (Manhattan Distance) เป็นหน่วยเซนติเมตร
                dx = abs(self.mouse_pos[0] - self.cheese_pos[0])
                dy = abs(self.mouse_pos[1] - self.cheese_pos[1])
                distance_cm = (dx + dy) * self.cell_scale_cm
                
                print(f"\n[⏳ ก้าวที่ {self.step_count + 1} | รอคำสั่ง W/A/S/D หรือ q]")
                self.print_maze()
                
                # 2. ส่งค่าเข้าฟังค์ชั่นควบคุมของนักศึกษา (รับแค่ ระยะกลิ่น และ สถานะชน)
                action = mouse_algo.control_function(distance_cm, self.was_collision)
                
                # 3. อัปเดตการเคลื่อนที่ในระบบ
                row, col = self.mouse_pos
                new_row, new_col = row, col

                if action == 'UP': new_row -= 1
                elif action == 'DOWN': new_row += 1
                elif action == 'LEFT': new_col -= 1
                elif action == 'RIGHT': new_col += 1
                
                # ตรวจสอบขอบเขตและการชนกำแพง
                if (0 <= new_row < self.size) and (0 <= new_col < self.size) and self.maze[new_row][new_col] != 1:
                    self.mouse_pos = (new_row, new_col)
                    self.was_collision = False
                else:
                    self.was_collision = True # ชนกำแพง (ตำแหน่งเดิม)
                    
                self.step_count += 1
                print("\n[🔄 แผนที่หลังจากการเคลื่อนที่ครั้งที่ %d]" % self.step_count)
                self.print_maze()
        except KeyboardInterrupt:
            print("\n[⏹️ ยกเลิกการเดินด้วยผู้ใช้]")

        print("\n==================================================")
        print("--- 🏁 ผลการทดสอบ 🏁 ---")
        if self.mouse_pos == self.cheese_pos:
            actual_dist_m = (self.step_count * self.cell_scale_cm) / 100
            print(f"🎉 SUCCESS: หนูเดินทางถึงเป้าหมายสำเร็จ!")
            print(f"⏱️ จำนวนก้าวที่ใช้จริง: {self.step_count} ก้าว (ขั้นต่ำที่เป็นไปได้คือ {self.shortest_path_len} ก้าว)")
            print(f"🏃 ระยะทางวิ่งรวมในโลกจริง: {actual_dist_m:.2f} เมตร")
        else:
            print(f"❌ FAIL: หนูหลงทางหรือเดินชนจนหมดแรงครบ {self.max_steps} ก้าว")
        print("==================================================")
        
        print("[🗺️ แผนที่สรุปหลังจบเกม]")
        self.print_maze()


# =====================================================================
# 🎯 ส่วนที่นักศึกษาต้องนำไปออกแบบ Logic (Student Workspace)
# =====================================================================
class StudentMouseAlgorithm:
    """สมองหนู 3 โหมด — ทุกโหมดสั่งเดินด้วยปุ่ม W/A/S/D เท่านั้น

      manual : คนกดปุ่ม W A S D เอง
      random : สุ่มปุ่มล้วน (ไว้เทียบผล)
      auto   : อัลกอริทึม "cheese-locator" ย้ายมาจาก aut_game/before_integral
               (rat/algorithm2.py) แล้วดัดแปลงให้ใช้เซ็นเซอร์ของไฟล์นี้

    หนูรู้แค่ 2 อย่างต่อ 1 ก้าว: กลิ่นชีส (ระยะ cm) และ ก้าวที่แล้วชนไหม
    จึงต้องสร้างแผนที่ในหัวเองทั้งหมด:

      1. DEAD RECKONING - จำว่าสั่งปุ่มอะไรไป ถ้าไม่ชน = ขยับ 1 ช่อง
         ถ้าชน = ช่องนั้นเป็นกำแพง จำไว้ทั้งสองด้าน (พิกัดสัมพัทธ์ เริ่ม (0,0))
      2. LOCATE - กลิ่นคือระยะ Manhattan ที่แน่นอน ช่องที่เป็นชีสได้จึงเป็น
         "วงแหวนเพชร" รอบตัว ยืนที่ใหม่แล้วเอาวงแหวนมาตัดกันไปเรื่อย ๆ
         เหลือช่องเดียวเมื่อไหร่ = รู้ตำแหน่งชีสเป๊ะ ๆ (ขนาด 1 ช่องกี่ cm
         ก็คำนวณเอาเอง ไม่ฮาร์ดโค้ด)
      3. CHASE - รู้ชีสแล้ว: BFS หาเส้นทางสั้นสุด โดยถือว่าช่องที่ยังไม่รู้
         คือเดินได้ ชนเมื่อไหร่ก็จำกำแพงแล้ววางแผนใหม่ทุกก้าว (ไม่เก็บแผนเก่า)
      4. EXPLORE / BACKTRACK - ยังไม่รู้ชีส: เดินหาที่ใหม่โดยเลือกทางที่กลิ่น
         แรงที่สุด ถ้าตันก็ BFS ย้อนทางที่จำได้ไปยังจุดที่ยังมีทางให้ลอง
    """

    # ปุ่มเดิน 4 ปุ่มเท่านั้น -> (แถว, คอลัมน์) ตามระบบพิกัดของสนาม
    STEP = {'w': (-1, 0), 'a': (0, -1), 's': (1, 0), 'd': (0, 1)}
    BACK = {'w': 's', 's': 'w', 'a': 'd', 'd': 'a'}
    KEY_ORDER = ('w', 'a', 's', 'd')
    UNKNOWN, OPEN, WALL = 'unknown', 'open', 'wall'
    POCKET_CAP = 32          # ซอกที่ใหญ่กว่านี้ ปล่อยให้เดินสำรวจตามปกติ
    SEARCH_MARGINS = (2, 6, 16, 48)   # ระยะขอบที่ยอมให้ BFS อ้อมออกนอกพื้นที่ที่เคยเดิน

    def __init__(self, mode="manual"):
        """
        นักศึกษาสามารถสร้างตัวแปรสำหรับเก็บ Memory/State ของหนูในนี้ได้
        """
        self.mode = (mode or "manual").lower()
        if self.mode not in {"manual", "random", "auto"}:
            self.mode = "manual"
        if self.mode == "random":
            self.mode = self._pick_brain()
        self.last_distance = None
        self.last_action = None
        self._control_hint_shown = False

        # ---------------- ความจำของหนู (ใช้ในโหมด auto) ----------------
        self.pos = (0, 0)          # พิกัดสัมพัทธ์ จุดปล่อยตัว = (0,0)
        self.walls = {}            # (ช่อง, ปุ่ม) -> OPEN / WALL (จำสองด้าน)
        self.visited = set()       # ช่องที่เคยยืน
        self.blocked = set()       # ช่องที่ชนแล้ว = กำแพงแน่นอน
        self.unit_cm = None        # 1 ช่องกี่เซนติเมตร (หาเอาเองจากกลิ่น)
        self.candidates = None     # ช่องที่ยังเป็นไปได้ว่าชีสอยู่
        self.cheese = None         # ตำแหน่งชีสเมื่อฟันธงได้แล้ว
        self.brain_mode = 'locate'
        self.last_key = None
        self._pending = None       # (ช่อง, ปุ่ม) ของก้าวที่เพิ่งสั่งออกไป
        self._last_sample = None   # (ช่อง, กลิ่น cm) ครั้งก่อน
        self._samples = []         # กลิ่นที่ยังแปลงเป็นช่องไม่ได้ (ยังไม่รู้ unit)

    def _pick_brain(self):
        """โหมดที่ไม่ใช้มือคน: เลือกระหว่างอัลกอริทึมจริงกับสุ่มล้วน"""
        print("เลือกสมองของหนู:")
        print("  1. Auto Algorithm - cheese-locator (path planning)")
        print("  2. Random Walk    - สุ่มปุ่มล้วน")
        choice = input("เลือก 1 หรือ 2 [1]: ").strip().lower()
        return "random" if choice in {"2", "random"} else "auto"

    # ================= ส่วนที่ 1: ความจำ + การเดาตำแหน่งตัวเอง =================
    def _neighbor(self, cell, key):
        dr, dc = self.STEP[key]
        return (cell[0] + dr, cell[1] + dc)

    @staticmethod
    def _manhattan(a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def _wall_state(self, cell, key):
        return self.walls.get((cell, key), self.UNKNOWN)

    def _learn_wall(self, cell, key, is_open):
        """จำกำแพง/ทางเปิดจากทั้งสองฝั่งของผนังเดียวกัน"""
        state = self.OPEN if is_open else self.WALL
        self.walls[(cell, key)] = state
        self.walls[(self._neighbor(cell, key), self.BACK[key])] = state
        if not is_open:
            self.blocked.add(self._neighbor(cell, key))

    def _update_memory(self, was_collision):
        """อ่านผลของก้าวที่แล้ว: ชน = เจอกำแพง, ไม่ชน = ขยับไป 1 ช่อง"""
        if self._pending is not None:
            cell, key = self._pending
            self._learn_wall(cell, key, not was_collision)
            if not was_collision:
                self.pos = self._neighbor(cell, key)
            self._pending = None
        self.visited.add(self.pos)

    # ================= ส่วนที่ 2: หาว่าชีสอยู่ช่องไหน (Triangulation) =========
    def _observe(self, distance_cm):
        """เก็บกลิ่นที่จุดปัจจุบัน แล้วตัดช่องที่เป็นชีสไม่ได้ทิ้ง"""
        if self.unit_cm is None and self._last_sample is not None:
            prev_cell, prev_cm = self._last_sample
            if prev_cell != self.pos:
                gap = abs(distance_cm - prev_cm)
                if gap > 0:
                    # เดิน 1 ช่อง กลิ่นเปลี่ยนพอดี 1 ช่อง -> ได้สเกลของสนาม
                    self.unit_cm = gap
        self._last_sample = (self.pos, distance_cm)
        self._samples.append((self.pos, distance_cm))
        if self.unit_cm is None:
            return
        while self._samples:
            cell, cm = self._samples.pop(0)
            self._fold_sample(cell, cm)

    def _ring(self, center, radius):
        """ช่องทั้งหมดที่อยู่ห่างจาก center เท่ากับ radius พอดี (วงแหวนเพชร)"""
        row, col = center
        out = set()
        for dr in range(-radius, radius + 1):
            dc = radius - abs(dr)
            out.add((row + dr, col + dc))
            out.add((row + dr, col - dc))
        return out

    def _fold_sample(self, cell, distance_cm):
        radius = int(round(distance_cm / self.unit_cm))
        ring = self._ring(cell, radius)
        if self.candidates is None:
            self.candidates = ring
        else:
            self.candidates &= ring
        self.candidates -= self.visited   # เคยยืนแล้วยังไม่ชนะ = ไม่ใช่ชีส
        self.candidates -= self.blocked   # กำแพงเก็บชีสไม่ได้
        if not self.candidates:           # กันข้อมูลเพี้ยน: เริ่มนับใหม่จากค่าล่าสุด
            self.candidates = ring - self.visited - self.blocked
        if len(self.candidates) == 1:
            self.cheese = next(iter(self.candidates))

    def _smell(self, cell):
        """กลิ่นที่ช่องนี้ควรจะเป็น: รู้ชีสแล้วก็ตอบตรง ๆ ไม่รู้ก็เฉลี่ยผู้ต้องสงสัย"""
        if self.cheese is not None:
            return float(self._manhattan(cell, self.cheese))
        if self.candidates:
            return sum(self._manhattan(cell, q)
                       for q in self.candidates) / len(self.candidates)
        return 0.0

    # ================= ส่วนที่ 3: วิ่งเข้าหาชีส / เข้าหาผู้ต้องสงสัย ==========
    def _chase_key(self):
        """BFS ไปหาเป้าหมาย โดยถือว่าช่องที่ยังไม่รู้ = เดินได้ (คิดใหม่ทุกก้าว)

        ยังไม่ฟันธงว่าชีสอยู่ช่องไหน ก็ไม่ต้องรอ: ผู้ต้องสงสัยทุกช่องอยู่ห่าง
        เท่ากันหมด (เท่ากับกลิ่นล่าสุด) จึงวิ่งเข้าหาช่องที่ไปถึงได้เร็วที่สุด
        ระหว่างทางกลิ่นใหม่จะตัดผู้ต้องสงสัยทิ้งไปเองจนเหลือช่องเดียว"""
        goals = {self.cheese} if self.cheese is not None else (self.candidates or set())
        goals = goals - self.visited
        if not goals:
            return None
        for margin in self.SEARCH_MARGINS:
            key = self._bfs_first_step(goals, margin)
            if key is not None:
                return key
        return None

    def _bfs_first_step(self, goals, margin):
        known = self.visited | {self.pos} | goals
        lo_r = min(c[0] for c in known) - margin
        hi_r = max(c[0] for c in known) + margin
        lo_c = min(c[1] for c in known) - margin
        hi_c = max(c[1] for c in known) + margin
        prev = {self.pos: None}
        queue = deque([self.pos])
        while queue:
            cur = queue.popleft()
            if cur in goals:
                step = cur                      # ไล่โซ่กลับมาหาก้าวแรก
                while prev[step] is not None and prev[step] != self.pos:
                    step = prev[step]
                if prev[step] is None:
                    return None                 # ยืนอยู่บนเป้าหมายแล้ว
                for key in self.KEY_ORDER:
                    if self._neighbor(self.pos, key) == step:
                        return key
                return None
            for key in self._expand_order(cur):
                nxt = self._neighbor(cur, key)
                if nxt in prev or nxt in self.blocked:
                    continue
                if self._wall_state(cur, key) == self.WALL:
                    continue
                if not (lo_r <= nxt[0] <= hi_r and lo_c <= nxt[1] <= hi_c):
                    continue
                prev[nxt] = cur
                queue.append(nxt)
        return None

    def _expand_order(self, cell):
        """เส้นทางยาวเท่ากัน ให้เลือกทางที่เดินตรงตามทิศเดิมก่อน
        (วัดผลแล้วเดินน้อยก้าวกว่า และไม่เปลี่ยนใจไปมา)"""
        return sorted(self.KEY_ORDER,
                      key=lambda k: (k != self.last_key,
                                     self.KEY_ORDER.index(k)))

    # ================= ส่วนที่ 4: สำรวจ / ย้อนกลับ เมื่อยังไม่รู้ตำแหน่งชีส ====
    def _pocket_without_cheese(self, cell):
        """จริง เมื่อช่องนี้เปิดเข้าไปในซอกเล็ก ๆ ที่ถูกล้อมด้วยช่องที่เคยเดิน
        และพิสูจน์ได้ว่าไม่มีชีส -> ไม่ต้องเสียก้าวไปลอง"""
        if self.cheese is None or cell in self.visited:
            return False
        seen = {cell}
        stack = [cell]
        while stack:
            cur = stack.pop()
            if cur == self.cheese:
                return False
            for key in self.KEY_ORDER:
                nxt = self._neighbor(cur, key)
                if nxt not in self.visited and nxt not in seen:
                    if len(seen) >= self.POCKET_CAP:
                        return False      # ซอกใหญ่เกินจะฟันธง
                    seen.add(nxt)
                    stack.append(nxt)
        return True

    def _options(self, cell, new_ground_only):
        """ทิศที่ยังคุ้มจะลองจากช่องนี้: ยังไม่เคยลอง หรือ เปิดไปหาช่องใหม่"""
        out = []
        for key in self.KEY_ORDER:
            nxt = self._neighbor(cell, key)
            state = self._wall_state(cell, key)
            if state == self.OPEN and nxt not in self.visited:
                pass
            elif state == self.UNKNOWN and not (new_ground_only
                                                and nxt in self.visited):
                pass
            else:
                continue
            if new_ground_only and self._pocket_without_cheese(nxt):
                continue
            out.append(key)
        return out

    def _explore_key(self, new_ground_only):
        frontier = self._options(self.pos, new_ground_only)
        if frontier:
            self.brain_mode = 'explore'
            return min(frontier, key=lambda k: (
                self._smell(self._neighbor(self.pos, k)),
                0 if k == self.last_key else 1,      # กลิ่นเท่ากันค่อยเลือกเดินตรง
                self.KEY_ORDER.index(k)))
        back = self._backtrack_key(new_ground_only)
        if back is not None:
            self.brain_mode = 'backtrack'
        return back

    def _backtrack_key(self, new_ground_only):
        """BFS ผ่านทางเดินที่จำได้ ไปยังช่องที่ใกล้ที่สุดซึ่งยังมีทางให้ลอง
        ใกล้เท่ากันก็เลือกช่องที่กลิ่นแรงกว่า - คืนแค่ก้าวแรก คิดใหม่ทุกรอบ"""
        prev = {self.pos: None}
        depth = {self.pos: 0}
        queue = deque([self.pos])
        targets = []
        found_depth = None
        while queue:
            cur = queue.popleft()
            if found_depth is not None and depth[cur] > found_depth:
                break
            if cur != self.pos and self._options(cur, new_ground_only):
                targets.append(cur)
                found_depth = depth[cur]
                continue
            for key in self.KEY_ORDER:
                if self._wall_state(cur, key) != self.OPEN:
                    continue
                nxt = self._neighbor(cur, key)
                if nxt in self.visited and nxt not in prev:
                    prev[nxt] = cur
                    depth[nxt] = depth[cur] + 1
                    queue.append(nxt)
        if not targets:
            return None
        cell = min(targets, key=self._smell)
        while prev[cell] != self.pos:
            cell = prev[cell]
        for key in self.KEY_ORDER:
            if self._neighbor(self.pos, key) == cell:
                return key
        return None

    def _auto_key(self):
        """ตัดสินใจ 1 ปุ่มต่อ 1 ก้าว"""
        key = self._chase_key()
        if key is not None:
            self.brain_mode = 'chase' if self.cheese is not None else 'hunt'
            return key
        key = self._explore_key(True)
        if key is None:
            key = self._explore_key(False)   # ตาข่ายกันตาย: เลิกตัดตัวเลือกทิ้ง
        if key is None:
            self.brain_mode = 'lost'
            key = random.choice(self.KEY_ORDER)
        return key

    def _read_key(self):
        print("[⌨️ กด W/A/S/D เพื่อเดิน หรือ q เพื่อออก]", flush=True)
        if sys.stdin.isatty() and termios is not None and tty is not None:
            fd = sys.stdin.fileno()
            old_settings = termios.tcgetattr(fd)
            try:
                tty.setcbreak(fd)
                while True:
                    if select.select([sys.stdin], [], [], 0.2)[0]:
                        ch = sys.stdin.read(1).lower()
                        if ch in {'w', 'a', 's', 'd'}:
                            return ch
                        if ch in {'q', '\x03'}:
                            raise KeyboardInterrupt
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

        while True:
            text = input("คำสั่ง: ").strip().lower()
            if text in {'w', 'a', 's', 'd'}:
                return text
            if text in {'q', 'quit', 'exit'}:
                raise KeyboardInterrupt

    def _map_key_to_action(self, key):
        if key == 'w':
            return 'UP'
        if key == 's':
            return 'DOWN'
        if key == 'a':
            return 'LEFT'
        if key == 'd':
            return 'RIGHT'
        if key == 'q':
            raise KeyboardInterrupt
        return None

    def control_function(self, distance_to_cheese, was_collision):
        """
        ฟังค์ชั่นควบคุมการเคลื่อนที่ของหนู (เรียกใช้ทีละ 1 stage/ก้าว)
        
        📥 INPUTS:
          1. distance_to_cheese (float) : ระยะห่างจากชีสในหน่วยเซนติเมตร
          2. was_collision (bool)       : สถานะว่าก้าวที่แล้วเดินชนกำแพงหรือไม่ (True/False)
          
        📤 OUTPUT:
          - Return สตริงคำสั่งทิศทาง: 'UP', 'DOWN', 'LEFT', หรือ 'RIGHT' เท่านั้น
        """
        if not self._control_hint_shown:
            if self.mode == "auto":
                print("[🤖 โหมด Auto Algorithm: cheese-locator (สั่งเดินด้วย W/A/S/D)]",
                      flush=True)
            elif self.mode == "random":
                print("[🎲 โหมด Random Control]", flush=True)
            else:
                print("[⌨️ โหมด Manual Control: ใช้ W/A/S/D]", flush=True)
            self._control_hint_shown = True

        self.last_distance = distance_to_cheese
        if self.mode == "random":
            action = random.choice(['UP', 'DOWN', 'LEFT', 'RIGHT'])
            self.last_action = action
            return action

        if self.mode == "auto":
            self._update_memory(was_collision)     # 1. อ่านผลก้าวที่แล้ว
            self._observe(distance_to_cheese)      # 2. ดมกลิ่น + ตัดผู้ต้องสงสัย
            key = self._auto_key()                 # 3. คิดว่าจะกดปุ่มไหน
            self._pending = (self.pos, key)
            self.last_key = key
            print(f"[🤖 กด {key.upper()}] mode={self.brain_mode} "
                  f"| ตำแหน่ง(สัมพัทธ์)={self.pos} "
                  f"| ชีส={self.cheese if self.cheese else '?'} "
                  f"| ผู้ต้องสงสัย={len(self.candidates or ())} ช่อง", flush=True)
            action = self._map_key_to_action(key)  # เดินผ่านปุ่ม W/A/S/D เท่านั้น
            self.last_action = action
            return action

        while True:
            key = self._read_key()
            action = self._map_key_to_action(key)
            if action is not None:
                self.last_action = action
                return action


# =====================================================================
# 🚀 รันระบบทดสอบ (Main Execution)
# =====================================================================
if __name__ == "__main__":
    print("เลือกโหมดควบคุม:")
    print("1. Manual Control  (ให้ผู้ใช้กด W/A/S/D)")
    print("2. Random Control  (ใช้เพื่อสอน path planning)")
    choice = input("เลือก 1 หรือ 2 [1]: ").strip().lower()
    mode = "manual" if choice not in {"2", "random"} else "random"

    # 1. สร้างสนามแบบสุ่มแต่คงเดิมด้วย Seed ที่กำหนด
    sim = MazeSimulator30x30(size=30, min_steps=30, seed=MAZE_SEED)
    
    # 2. นำโค้ดอัลกอริทึมของนักศึกษาเข้ามาทดสอบ
    student_controller = StudentMouseAlgorithm(mode=mode)
    
    # 3. รันการจำลอง
    sim.run_simulation(student_controller)