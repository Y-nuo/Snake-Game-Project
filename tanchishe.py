import pygame
import sys
import random
import sqlite3
import time
from datetime import datetime
from enum import Enum
import os

# 抑制pygame的警告信息
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'

# 初始化pygame
pygame.init()
pygame.display.init()

# 颜色定义
BLACK = (15, 15, 25)
WHITE = (245, 245, 255)
RED = (255, 69, 58)
GREEN = (48, 209, 88)
DARK_GREEN = (0, 150, 50)
BLUE = (10, 132, 255)
YELLOW = (255, 214, 10)
GRAY = (142, 142, 147)
ORANGE = (255, 159, 10)
PURPLE = (175, 82, 222)
CYAN = (100, 210, 255)
DARK_GRAY = (28, 28, 35)
GOLD = (255, 215, 0)

# 游戏设置
CELL_SIZE = 22
GRID_WIDTH = 30
GRID_HEIGHT = 25
SCREEN_WIDTH = CELL_SIZE * GRID_WIDTH + 280
SCREEN_HEIGHT = CELL_SIZE * GRID_HEIGHT
FPS = 10


def get_chinese_font(size, bold=False):
    """获取中文字体"""
    font_paths = [
        'C:/Windows/Fonts/msyh.ttc',
        'C:/Windows/Fonts/simhei.ttf',
        'C:/Windows/Fonts/simkai.ttf',
        '/System/Library/Fonts/PingFang.ttc',
        '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
    ]

    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                font = pygame.font.Font(font_path, size)
                if bold:
                    font.set_bold(True)
                return font
            except:
                continue

    return pygame.font.Font(None, size)


class Button:
    """现代化按钮类"""

    def __init__(self, x, y, width, height, text, color, hover_color, text_color=WHITE):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.text_color = text_color
        self.is_hovered = False
        self.animation_progress = 0

    def draw(self, screen, font):
        if self.is_hovered:
            self.animation_progress = min(1.0, self.animation_progress + 0.1)
        else:
            self.animation_progress = max(0, self.animation_progress - 0.1)

        current_color = [
            self.color[i] + (self.hover_color[i] - self.color[i]) * self.animation_progress
            for i in range(3)
        ]

        pygame.draw.rect(screen, current_color, self.rect, border_radius=10)
        pygame.draw.rect(screen, WHITE, self.rect, 2, border_radius=10)

        text_surface = font.render(self.text, True, self.text_color)
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.is_hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.is_hovered:
                return True
        return False


class InputBox:
    """输入框类"""

    def __init__(self, x, y, width, height, prompt, is_password=False):
        self.rect = pygame.Rect(x, y, width, height)
        self.prompt = prompt
        self.is_password = is_password
        self.text = ""
        self.active = False
        self.color = GRAY
        self.active_color = GOLD

    def draw(self, screen, font):
        # 绘制提示文字
        prompt_surface = font.render(self.prompt, True, WHITE)
        screen.blit(prompt_surface, (self.rect.x, self.rect.y - 30))

        # 绘制输入框背景
        color = self.active_color if self.active else self.color
        pygame.draw.rect(screen, BLACK, self.rect, border_radius=8)
        pygame.draw.rect(screen, color, self.rect, 2, border_radius=8)

        # 显示输入内容
        display_text = "*" * len(self.text) if self.is_password else self.text
        if len(display_text) > 20:
            display_text = "..." + display_text[-17:]

        text_surface = font.render(display_text, True, WHITE)
        text_x = self.rect.x + 10
        text_y = self.rect.y + (self.rect.height - text_surface.get_height()) // 2
        screen.blit(text_surface, (text_x, text_y))

        # 光标
        if self.active and (pygame.time.get_ticks() // 500) % 2 == 0:
            cursor_x = text_x + text_surface.get_width() + 2
            cursor_y = text_y
            pygame.draw.line(screen, GOLD,
                             (cursor_x, cursor_y),
                             (cursor_x, cursor_y + text_surface.get_height()), 2)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
            return False
        elif event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_RETURN:
                return True  # 输入完成
            elif event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            else:
                if event.unicode and ord(event.unicode) >= 32 and len(self.text) < 20:
                    self.text += event.unicode
        return False


class Direction(Enum):
    UP = 1
    DOWN = 2
    LEFT = 3
    RIGHT = 4


class SnakeGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("贪吃蛇游戏")
        self.clock = pygame.time.Clock()

        self.font = get_chinese_font(22)
        self.title_font = get_chinese_font(48, True)
        self.subtitle_font = get_chinese_font(28, True)
        self.small_font = get_chinese_font(16)

        self.init_database()

        self.current_user = None
        self.current_user_id = None

        self.snake = []
        self.food_pos = None
        self.direction = Direction.RIGHT
        self.score = 0
        self.add_score = 10
        self.game_start_time = None
        self.game_over = False
        self.paused = False
        self.speed = 10
        self.particles = []

        self.main_menu()

    def init_database(self):
        """初始化数据库"""
        self.conn = sqlite3.connect('snake_game.db')
        self.cursor = self.conn.cursor()

        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                register_time TEXT NOT NULL
            )
        ''')

        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS game_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                start_time TEXT NOT NULL,
                duration INTEGER NOT NULL,
                score INTEGER NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')

        self.conn.commit()

    def draw_gradient_background(self):
        """绘制渐变背景"""
        for y in range(SCREEN_HEIGHT):
            ratio = y / SCREEN_HEIGHT
            color = (
                int(15 * (1 - ratio) + 28 * ratio),
                int(15 * (1 - ratio) + 28 * ratio),
                int(25 * (1 - ratio) + 35 * ratio)
            )
            pygame.draw.line(self.screen, color, (0, y), (SCREEN_WIDTH, y))

    def draw_rounded_rect(self, rect, color, radius=10):
        """绘制圆角矩形"""
        pygame.draw.rect(self.screen, color, rect, border_radius=radius)

    def draw_snake_icon(self, x, y, size=30):
        """绘制蛇图标"""
        pygame.draw.circle(self.screen, GREEN, (x, y), size // 2)
        pygame.draw.circle(self.screen, WHITE, (x - 8, y - 5), 4)
        pygame.draw.circle(self.screen, WHITE, (x + 8, y - 5), 4)
        pygame.draw.circle(self.screen, BLACK, (x - 8, y - 5), 2)
        pygame.draw.circle(self.screen, BLACK, (x + 8, y - 5), 2)
        body_x = [x - 15, x - 30]
        for bx in body_x:
            pygame.draw.circle(self.screen, GREEN, (bx, y), size // 3)

    def register_screen(self):
        """用户注册界面"""
        # 创建输入框
        username_box = InputBox(SCREEN_WIDTH // 2 - 150, 280, 300, 50, "用户名:", False)
        password_box = InputBox(SCREEN_WIDTH // 2 - 150, 380, 300, 50, "密码:", True)
        confirm_box = InputBox(SCREEN_WIDTH // 2 - 150, 480, 300, 50, "确认密码:", True)

        # 创建按钮
        register_btn = Button(SCREEN_WIDTH // 2 - 130, 560, 120, 45, "注册", GREEN, DARK_GREEN)
        back_btn = Button(SCREEN_WIDTH // 2 + 10, 560, 120, 45, "返回", RED, (200, 40, 30))

        input_boxes = [username_box, password_box, confirm_box]
        current_box = 0
        input_boxes[current_box].active = True

        running = True

        while running:
            self.draw_gradient_background()

            # 标题
            self.draw_text_center("用户注册", 120, GOLD, self.title_font)

            # 绘制输入框
            for box in input_boxes:
                box.draw(self.screen, self.font)

            # 绘制按钮
            register_btn.draw(self.screen, self.font)
            back_btn.draw(self.screen, self.font)

            # 提示信息
            self.draw_text_center("点击输入框开始输入，按 Enter 切换", SCREEN_HEIGHT - 60, GRAY, self.small_font)

            pygame.display.flip()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_TAB or event.key == pygame.K_RETURN:
                        # 切换输入框
                        input_boxes[current_box].active = False
                        current_box = (current_box + 1) % len(input_boxes)
                        input_boxes[current_box].active = True
                    elif event.key == pygame.K_ESCAPE:
                        return  # 返回主菜单

                # 处理输入框事件
                for box in input_boxes:
                    if box.handle_event(event):
                        # 按回车键完成当前输入框
                        if box == username_box and username_box.text:
                            current_box = 1
                            input_boxes[0].active = False
                            input_boxes[1].active = True
                        elif box == password_box and password_box.text:
                            current_box = 2
                            input_boxes[1].active = False
                            input_boxes[2].active = True
                        elif box == confirm_box and confirm_box.text:
                            # 尝试注册
                            username = username_box.text
                            password = password_box.text
                            confirm = confirm_box.text

                            if not username:
                                self.show_message("请输入用户名!", RED)
                            elif not password:
                                self.show_message("请输入密码!", RED)
                            elif password != confirm:
                                self.show_message("两次输入的密码不一致!", RED)
                            else:
                                # 检查用户名是否存在
                                self.cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
                                if self.cursor.fetchone():
                                    self.show_message("用户名已存在!", RED)
                                else:
                                    register_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                    self.cursor.execute(
                                        "INSERT INTO users (username, password, register_time) VALUES (?, ?, ?)",
                                        (username, password, register_time)
                                    )
                                    self.conn.commit()
                                    self.show_message(f"注册成功! 欢迎 {username}", GREEN)
                                    return  # 返回主菜单

                # 处理按钮事件
                if register_btn.handle_event(event):
                    # 尝试注册
                    username = username_box.text
                    password = password_box.text
                    confirm = confirm_box.text

                    if not username:
                        self.show_message("请输入用户名!", RED)
                    elif not password:
                        self.show_message("请输入密码!", RED)
                    elif password != confirm:
                        self.show_message("两次输入的密码不一致!", RED)
                    else:
                        self.cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
                        if self.cursor.fetchone():
                            self.show_message("用户名已存在!", RED)
                        else:
                            register_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            self.cursor.execute(
                                "INSERT INTO users (username, password, register_time) VALUES (?, ?, ?)",
                                (username, password, register_time)
                            )
                            self.conn.commit()
                            self.show_message(f"注册成功! 欢迎 {username}", GREEN)
                            return

                if back_btn.handle_event(event):
                    return  # 返回主菜单

            self.clock.tick(60)

    def login_screen(self):
        """用户登录界面"""
        # 创建输入框
        username_box = InputBox(SCREEN_WIDTH // 2 - 150, 300, 300, 50, "用户名:", False)
        password_box = InputBox(SCREEN_WIDTH // 2 - 150, 400, 300, 50, "密码:", True)

        # 创建按钮
        login_btn = Button(SCREEN_WIDTH // 2 - 130, 500, 120, 45, "登录", GREEN, DARK_GREEN)
        back_btn = Button(SCREEN_WIDTH // 2 + 10, 500, 120, 45, "返回", RED, (200, 40, 30))

        input_boxes = [username_box, password_box]
        current_box = 0
        input_boxes[current_box].active = True

        running = True

        while running:
            self.draw_gradient_background()

            # 标题
            self.draw_text_center("用户登录", 150, GOLD, self.title_font)

            # 绘制输入框
            for box in input_boxes:
                box.draw(self.screen, self.font)

            # 绘制按钮
            login_btn.draw(self.screen, self.font)
            back_btn.draw(self.screen, self.font)

            # 提示信息
            self.draw_text_center("点击输入框开始输入", SCREEN_HEIGHT - 60, GRAY, self.small_font)

            pygame.display.flip()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_TAB or event.key == pygame.K_RETURN:
                        input_boxes[current_box].active = False
                        current_box = (current_box + 1) % len(input_boxes)
                        input_boxes[current_box].active = True
                    elif event.key == pygame.K_ESCAPE:
                        return

                # 处理输入框事件
                for box in input_boxes:
                    if box.handle_event(event):
                        # 按回车键尝试登录
                        username = username_box.text
                        password = password_box.text

                        if username and password:
                            self.cursor.execute(
                                "SELECT id, username FROM users WHERE username = ? AND password = ?",
                                (username, password)
                            )
                            user = self.cursor.fetchone()

                            if user:
                                self.current_user_id, self.current_user = user
                                self.show_message(f"登录成功! 欢迎 {self.current_user}", GREEN)
                                return True
                            else:
                                self.show_message("用户名或密码错误!", RED)
                                password_box.text = ""  # 清空密码

                # 处理按钮事件
                if login_btn.handle_event(event):
                    username = username_box.text
                    password = password_box.text

                    if not username:
                        self.show_message("请输入用户名!", RED)
                    elif not password:
                        self.show_message("请输入密码!", RED)
                    else:
                        self.cursor.execute(
                            "SELECT id, username FROM users WHERE username = ? AND password = ?",
                            (username, password)
                        )
                        user = self.cursor.fetchone()

                        if user:
                            self.current_user_id, self.current_user = user
                            self.show_message(f"登录成功! 欢迎 {self.current_user}", GREEN)
                            return True
                        else:
                            self.show_message("用户名或密码错误!", RED)
                            password_box.text = ""

                if back_btn.handle_event(event):
                    return False

            self.clock.tick(60)

    def show_message(self, message, color, duration=1.5):
        """显示消息"""
        start_time = time.time()
        while time.time() - start_time < duration:
            self.draw_gradient_background()

            dialog_rect = pygame.Rect(SCREEN_WIDTH // 2 - 200, SCREEN_HEIGHT // 2 - 60, 400, 120)
            self.draw_rounded_rect(dialog_rect, DARK_GRAY, 15)
            pygame.draw.rect(self.screen, color, dialog_rect, 2, 15)

            words = message.split()
            lines = []
            current_line = ""
            for word in words:
                if len(current_line + word) < 20:
                    current_line += word + " "
                else:
                    lines.append(current_line)
                    current_line = word + " "
            if current_line:
                lines.append(current_line)

            if not lines:
                lines = [message]

            start_y = SCREEN_HEIGHT // 2 - len(lines) * 15
            for i, line in enumerate(lines):
                text_surface = self.font.render(line.strip(), True, color)
                text_rect = text_surface.get_rect(center=(SCREEN_WIDTH // 2, start_y + i * 30))
                self.screen.blit(text_surface, text_rect)

            pygame.display.flip()
            self.clock.tick(60)

    def main_menu(self):
        """主菜单"""
        menu_items = ["用户注册", "用户登录", "退出游戏"]
        buttons = []
        selected = 0

        for i, item in enumerate(menu_items):
            btn = Button(SCREEN_WIDTH // 2 - 120, 280 + i * 70, 240, 50,
                         item, DARK_GRAY, BLUE, WHITE)
            buttons.append(btn)

        animation_offset = 0
        animation_direction = 1

        while not self.current_user:
            self.draw_gradient_background()

            animation_offset += 0.05 * animation_direction
            if animation_offset > 10 or animation_offset < -10:
                animation_direction *= -1

            self.draw_snake_icon(SCREEN_WIDTH // 2, 100 + animation_offset, 60)

            title_y = 180 + animation_offset * 0.5
            title_text = self.title_font.render("贪吃蛇游戏", True, GOLD)
            title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, title_y))
            self.screen.blit(title_text, title_rect)

            subtitle = self.font.render("经典贪吃蛇，全新视觉体验", True, CYAN)
            subtitle_rect = subtitle.get_rect(center=(SCREEN_WIDTH // 2, title_y + 50))
            self.screen.blit(subtitle, subtitle_rect)

            for i, btn in enumerate(buttons):
                btn.draw(self.screen, self.font)
                if i == selected:
                    pygame.draw.rect(self.screen, GOLD, btn.rect, 3, 10)

            tip = self.small_font.render("使用 ↑ ↓ 选择, Enter 确认 (也可用鼠标点击)", True, GRAY)
            tip_rect = tip.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 50))
            self.screen.blit(tip, tip_rect)

            pygame.display.flip()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_UP:
                        selected = (selected - 1) % len(buttons)
                    elif event.key == pygame.K_DOWN:
                        selected = (selected + 1) % len(buttons)
                    elif event.key == pygame.K_RETURN:
                        if selected == 0:
                            self.register_screen()
                        elif selected == 1:
                            if self.login_screen():
                                self.show_instructions()
                                self.start_game()
                        elif selected == 2:
                            pygame.quit()
                            sys.exit()
                elif event.type == pygame.MOUSEMOTION:
                    for i, btn in enumerate(buttons):
                        btn.handle_event(event)
                        if btn.is_hovered:
                            selected = i
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    for i, btn in enumerate(buttons):
                        if btn.handle_event(event):
                            if i == 0:
                                self.register_screen()
                            elif i == 1:
                                if self.login_screen():
                                    self.show_instructions()
                                    self.start_game()
                            elif i == 2:
                                pygame.quit()
                                sys.exit()

            self.clock.tick(60)

    def draw_text_center(self, text, y, color=WHITE, font=None):
        """在屏幕中央绘制文字"""
        if font is None:
            font = self.font
        text_surface = font.render(text, True, color)
        text_rect = text_surface.get_rect(center=(SCREEN_WIDTH // 2, y))
        self.screen.blit(text_surface, text_rect)

    def draw_text(self, text, x, y, color=WHITE, font=None):
        """在指定位置绘制文字"""
        if font is None:
            font = self.font
        text_surface = font.render(text, True, color)
        self.screen.blit(text_surface, (x, y))

    def show_instructions(self):
        """显示游戏说明"""
        waiting = True

        while waiting:
            self.draw_gradient_background()

            panel_rect = pygame.Rect(50, 30, SCREEN_WIDTH - 100, SCREEN_HEIGHT - 60)
            panel_surface = pygame.Surface((panel_rect.width, panel_rect.height))
            panel_surface.set_alpha(200)
            panel_surface.fill(DARK_GRAY)
            self.screen.blit(panel_surface, panel_rect)
            pygame.draw.rect(self.screen, BLUE, panel_rect, 3, 15)

            instructions = [
                ("游 戏 说 明", GOLD, 55, self.title_font),
                (f"当前用户: {self.current_user}", YELLOW, 110, self.font),
                ("控 制 方 式", CYAN, 160, self.subtitle_font),
                ("方向键 ↑ ↓ ← →   控制蛇的移动", WHITE, 200, self.font),
                ("F1   加速游戏", WHITE, 235, self.font),
                ("F2   减速游戏", WHITE, 270, self.font),
                ("F5   查看历史记录", WHITE, 305, self.font),
                ("空格键   暂停/继续", WHITE, 340, self.font),
                ("ESC   退出游戏", WHITE, 375, self.font),
                ("游 戏 规 则", CYAN, 425, self.subtitle_font),
                ("1. 蛇不能撞墙或撞到自己", WHITE, 465, self.font),
                ("2. 每吃一个食物得10分", WHITE, 500, self.font),
                ("3. 速度越快，食物得分越高", WHITE, 535, self.font),
                ("按任意键开始游戏...", GREEN, 580, self.font)
            ]

            for text, color, y, font in instructions:
                self.draw_text_center(text, y, color, font)

            pygame.display.flip()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.KEYDOWN:
                    waiting = False

            self.clock.tick(60)

    def add_particle_effect(self, x, y):
        """添加粒子特效"""
        for _ in range(10):
            self.particles.append({
                'x': x,
                'y': y,
                'vx': random.uniform(-3, 3),
                'vy': random.uniform(-5, -1),
                'life': 30
            })

    def init_game(self):
        """初始化游戏"""
        center_x = GRID_WIDTH // 2
        center_y = GRID_HEIGHT // 2
        self.snake = [
            (center_x, center_y),
            (center_x - 1, center_y),
            (center_x - 2, center_y),
            (center_x - 3, center_y),
            (center_x - 4, center_y)
        ]

        self.direction = Direction.RIGHT
        self.score = 0
        self.add_score = 10
        self.speed = 10
        self.game_over = False
        self.paused = False
        self.game_start_time = time.time()

        self.generate_food()
        self.particles = []

    def generate_food(self):
        """生成食物"""
        if not self.snake:
            return
        while True:
            x = random.randint(0, GRID_WIDTH - 1)
            y = random.randint(0, GRID_HEIGHT - 1)
            if (x, y) not in self.snake:
                self.food_pos = (x, y)
                self.add_particle_effect(x * CELL_SIZE + CELL_SIZE // 2,
                                         y * CELL_SIZE + CELL_SIZE // 2)
                break

    def check_collision(self):
        """检查碰撞"""
        if not self.snake:
            return True
        head = self.snake[0]

        if (head[0] < 0 or head[0] >= GRID_WIDTH or
                head[1] < 0 or head[1] >= GRID_HEIGHT):
            return True

        if head in self.snake[1:]:
            return True

        return False

    def move_snake(self):
        """移动蛇"""
        head = self.snake[0]
        new_head = list(head)

        if self.direction == Direction.UP:
            new_head[1] -= 1
        elif self.direction == Direction.DOWN:
            new_head[1] += 1
        elif self.direction == Direction.LEFT:
            new_head[0] -= 1
        elif self.direction == Direction.RIGHT:
            new_head[0] += 1

        new_head = tuple(new_head)

        if new_head == self.food_pos:
            self.snake.insert(0, new_head)
            self.score += self.add_score
            self.add_particle_effect(new_head[0] * CELL_SIZE + CELL_SIZE // 2,
                                     new_head[1] * CELL_SIZE + CELL_SIZE // 2)
            self.generate_food()
        else:
            self.snake.insert(0, new_head)
            self.snake.pop()

        if self.check_collision():
            self.game_over = True

    def draw(self):
        """绘制游戏画面"""
        self.draw_gradient_background()

        game_area = pygame.Rect(0, 0, GRID_WIDTH * CELL_SIZE, SCREEN_HEIGHT)
        pygame.draw.rect(self.screen, BLACK, game_area)

        for x in range(0, GRID_WIDTH * CELL_SIZE, CELL_SIZE):
            pygame.draw.line(self.screen, DARK_GRAY, (x, 0), (x, SCREEN_HEIGHT), 1)
        for y in range(0, SCREEN_HEIGHT, CELL_SIZE):
            pygame.draw.line(self.screen, DARK_GRAY, (0, y), (GRID_WIDTH * CELL_SIZE, y), 1)

        if self.food_pos:
            food_rect = pygame.Rect(self.food_pos[0] * CELL_SIZE,
                                    self.food_pos[1] * CELL_SIZE,
                                    CELL_SIZE, CELL_SIZE)
            pygame.draw.rect(self.screen, RED, food_rect, border_radius=5)
            highlight = pygame.Rect(self.food_pos[0] * CELL_SIZE + 3,
                                    self.food_pos[1] * CELL_SIZE + 3,
                                    CELL_SIZE - 6, CELL_SIZE - 6)
            pygame.draw.rect(self.screen, (255, 150, 100), highlight, border_radius=3)

        for i, segment in enumerate(self.snake):
            rect = pygame.Rect(segment[0] * CELL_SIZE + 1,
                               segment[1] * CELL_SIZE + 1,
                               CELL_SIZE - 2, CELL_SIZE - 2)
            if i == 0:
                pygame.draw.rect(self.screen, DARK_GREEN, rect, border_radius=8)
                pygame.draw.rect(self.screen, GREEN, rect, 2, border_radius=8)
                if self.direction == Direction.RIGHT:
                    pygame.draw.circle(self.screen, WHITE, (rect.right - 7, rect.top + 7), 3)
                    pygame.draw.circle(self.screen, WHITE, (rect.right - 7, rect.bottom - 7), 3)
                    pygame.draw.circle(self.screen, BLACK, (rect.right - 7, rect.top + 7), 2)
                    pygame.draw.circle(self.screen, BLACK, (rect.right - 7, rect.bottom - 7), 2)
                elif self.direction == Direction.LEFT:
                    pygame.draw.circle(self.screen, WHITE, (rect.left + 7, rect.top + 7), 3)
                    pygame.draw.circle(self.screen, WHITE, (rect.left + 7, rect.bottom - 7), 3)
                    pygame.draw.circle(self.screen, BLACK, (rect.left + 7, rect.top + 7), 2)
                    pygame.draw.circle(self.screen, BLACK, (rect.left + 7, rect.bottom - 7), 2)
                elif self.direction == Direction.UP:
                    pygame.draw.circle(self.screen, WHITE, (rect.left + 7, rect.top + 7), 3)
                    pygame.draw.circle(self.screen, WHITE, (rect.right - 7, rect.top + 7), 3)
                    pygame.draw.circle(self.screen, BLACK, (rect.left + 7, rect.top + 7), 2)
                    pygame.draw.circle(self.screen, BLACK, (rect.right - 7, rect.top + 7), 2)
                else:
                    pygame.draw.circle(self.screen, WHITE, (rect.left + 7, rect.bottom - 7), 3)
                    pygame.draw.circle(self.screen, WHITE, (rect.right - 7, rect.bottom - 7), 3)
                    pygame.draw.circle(self.screen, BLACK, (rect.left + 7, rect.bottom - 7), 2)
                    pygame.draw.circle(self.screen, BLACK, (rect.right - 7, rect.bottom - 7), 2)
            else:
                ratio = i / len(self.snake)
                color = (int(GREEN[0] * (1 - ratio) + DARK_GREEN[0] * ratio),
                         int(GREEN[1] * (1 - ratio) + DARK_GREEN[1] * ratio),
                         int(GREEN[2] * (1 - ratio) + DARK_GREEN[2] * ratio))
                pygame.draw.rect(self.screen, color, rect, border_radius=5)

        for p in self.particles[:]:
            p['x'] += p['vx']
            p['y'] += p['vy']
            p['life'] -= 1
            if p['life'] <= 0:
                self.particles.remove(p)
            else:
                pygame.draw.circle(self.screen, RED[:3], (int(p['x']), int(p['y'])), 3)

        panel_x = GRID_WIDTH * CELL_SIZE + 15
        panel_rect = pygame.Rect(panel_x - 5, 10, SCREEN_WIDTH - panel_x - 10, SCREEN_HEIGHT - 20)
        self.draw_rounded_rect(panel_rect, DARK_GRAY, 10)
        pygame.draw.rect(self.screen, BLUE, panel_rect, 2, 10)

        self.draw_text("游戏信息", panel_x, 30, GOLD, self.subtitle_font)
        self.draw_text(f"玩家: {self.current_user}", panel_x, 80, WHITE, self.font)

        score_rect = pygame.Rect(panel_x, 120, 250, 100)
        self.draw_rounded_rect(score_rect, BLACK, 8)
        self.draw_text("当前得分", panel_x + 10, 135, YELLOW, self.small_font)
        self.draw_text(str(self.score), panel_x + 10, 165, GOLD, self.title_font)

        speed_rect = pygame.Rect(panel_x, 240, 250, 80)
        self.draw_rounded_rect(speed_rect, BLACK, 8)
        self.draw_text("游戏速度", panel_x + 10, 255, CYAN, self.small_font)
        self.draw_text(f"{self.speed}", panel_x + 10, 285, WHITE, self.title_font)
        self.draw_text(f"食物分值: {self.add_score}", panel_x + 10, 305, GRAY, self.small_font)

        self.draw_text("控制说明", panel_x, 350, GOLD, self.subtitle_font)
        controls = [
            "↑ ↓ ← → : 移动",
            "F1 : 加速",
            "F2 : 减速",
            "F5 : 查看日志",
            "空格 : 暂停",
            "ESC : 退出"
        ]
        y = 400
        for control in controls:
            self.draw_text(control, panel_x + 10, y, GRAY, self.small_font)
            y += 28

        if self.paused:
            pause_overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            pause_overlay.set_alpha(180)
            pause_overlay.fill(BLACK)
            self.screen.blit(pause_overlay, (0, 0))
            self.draw_text_center("游戏暂停", SCREEN_HEIGHT // 2, YELLOW, self.title_font)
            self.draw_text_center("按空格键继续", SCREEN_HEIGHT // 2 + 50, WHITE, self.font)

        pygame.display.flip()

    def show_game_logs(self):
        """显示游戏日志"""
        self.cursor.execute('''
            SELECT username, start_time, duration, score 
            FROM game_logs 
            WHERE user_id = ?
            ORDER BY start_time DESC
            LIMIT 20
        ''', (self.current_user_id,))

        logs = self.cursor.fetchall()

        viewing = True
        scroll_y = 0

        while viewing:
            self.draw_gradient_background()

            title_rect = pygame.Rect(0, 0, SCREEN_WIDTH, 80)
            self.draw_rounded_rect(title_rect, DARK_GRAY, 0)
            pygame.draw.rect(self.screen, GOLD, title_rect, 2, 0)
            self.draw_text_center("游戏历史记录", 45, GOLD, self.title_font)

            headers = ["用户名", "开始时间", "时长(秒)", "得分"]
            x_positions = [60, 220, 480, 620]
            for i, header in enumerate(headers):
                header_rect = pygame.Rect(x_positions[i] - 10, 100, 150, 35)
                self.draw_rounded_rect(header_rect, BLUE, 5)
                self.draw_text(header, x_positions[i], 110, WHITE, self.font)

            y = 150
            for i, log in enumerate(logs):
                if i >= scroll_y and i < scroll_y + 15:
                    username, start_time, duration, score = log
                    texts = [username, start_time[:19], str(duration), str(score)]

                    if i % 2 == 0:
                        row_rect = pygame.Rect(50, y + (i - scroll_y) * 35 - 5, SCREEN_WIDTH - 100, 35)
                        self.draw_rounded_rect(row_rect, DARK_GRAY, 5)

                    for j, text in enumerate(texts):
                        color = GOLD if j == 3 and int(score) > 100 else WHITE
                        self.draw_text(text, x_positions[j], y + (i - scroll_y) * 35, color, self.small_font)

            if len(logs) == 0:
                self.draw_text_center("暂无游戏记录", SCREEN_HEIGHT // 2, GRAY, self.title_font)

            self.draw_text_center("按 ESC 返回游戏, ↑ ↓ 滚动", SCREEN_HEIGHT - 40, GRAY, self.small_font)

            pygame.display.flip()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        viewing = False
                    elif event.key == pygame.K_UP and scroll_y > 0:
                        scroll_y -= 1
                    elif event.key == pygame.K_DOWN and scroll_y < len(logs) - 15:
                        scroll_y += 1

            self.clock.tick(60)

    def add_game_log(self, duration, score):
        """添加游戏日志"""
        start_time = datetime.fromtimestamp(self.game_start_time).strftime("%Y-%m-%d %H:%M:%S")
        self.cursor.execute('''
            INSERT INTO game_logs (user_id, username, start_time, duration, score)
            VALUES (?, ?, ?, ?, ?)
        ''', (self.current_user_id, self.current_user, start_time, duration, score))
        self.conn.commit()

    def handle_input(self):
        """处理输入"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP and self.direction != Direction.DOWN:
                    self.direction = Direction.UP
                elif event.key == pygame.K_DOWN and self.direction != Direction.UP:
                    self.direction = Direction.DOWN
                elif event.key == pygame.K_LEFT and self.direction != Direction.RIGHT:
                    self.direction = Direction.LEFT
                elif event.key == pygame.K_RIGHT and self.direction != Direction.LEFT:
                    self.direction = Direction.RIGHT
                elif event.key == pygame.K_SPACE:
                    self.paused = not self.paused
                elif event.key == pygame.K_ESCAPE:
                    return False
                elif event.key == pygame.K_F1 and not self.paused and self.speed < 20:
                    self.speed += 1
                    self.add_score += 2
                elif event.key == pygame.K_F2 and not self.paused and self.speed > 5:
                    self.speed -= 1
                    if self.add_score > 10:
                        self.add_score -= 2
                elif event.key == pygame.K_F5:
                    self.show_game_logs()

        return True

    def game_loop(self):
        """游戏主循环"""
        self.init_game()
        last_move = time.time()

        while not self.game_over:
            if not self.handle_input():
                duration = int(time.time() - self.game_start_time)
                self.add_game_log(duration, self.score)
                return

            if not self.paused:
                current_time = time.time()
                move_delay = 0.1 / (self.speed / 10)

                if current_time - last_move >= move_delay:
                    self.move_snake()
                    last_move = current_time

            self.draw()
            self.clock.tick(FPS)

        duration = int(time.time() - self.game_start_time)
        self.add_game_log(duration, self.score)
        self.game_over_screen()

    def game_over_screen(self):
        """游戏结束画面"""
        duration = int(time.time() - self.game_start_time)

        selected = 0
        options = ["重新开始", "返回主菜单", "退出游戏"]
        buttons = []

        for i, option in enumerate(options):
            btn = Button(SCREEN_WIDTH // 2 - 120, 380 + i * 55, 240, 45,
                         option, DARK_GRAY, GREEN if i == 0 else RED, WHITE)
            buttons.append(btn)

        while True:
            self.draw_gradient_background()

            title_text = self.title_font.render("游戏结束", True, RED)
            title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, 120))
            self.screen.blit(title_text, title_rect)

            score_card_y = 200
            score_rect = pygame.Rect(SCREEN_WIDTH // 2 - 180, score_card_y, 360, 110)
            self.draw_rounded_rect(score_rect, DARK_GRAY, 15)
            pygame.draw.rect(self.screen, GOLD, score_rect, 2, 15)

            score_text = self.subtitle_font.render(f"最终得分: {self.score}", True, YELLOW)
            score_rect_text = score_text.get_rect(center=(SCREEN_WIDTH // 2, score_card_y + 35))
            self.screen.blit(score_text, score_rect_text)

            duration_text = self.font.render(f"游戏时长: {duration} 秒", True, WHITE)
            duration_rect = duration_text.get_rect(center=(SCREEN_WIDTH // 2, score_card_y + 75))
            self.screen.blit(duration_text, duration_rect)

            for i, btn in enumerate(buttons):
                btn.draw(self.screen, self.font)
                if i == selected:
                    pygame.draw.rect(self.screen, GOLD, btn.rect, 3, 10)

            tip = self.small_font.render(" ", True, GRAY)
            tip_rect = tip.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 40))
            self.screen.blit(tip, tip_rect)

            pygame.display.flip()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_UP:
                        selected = (selected - 1) % len(buttons)
                    elif event.key == pygame.K_DOWN:
                        selected = (selected + 1) % len(buttons)
                    elif event.key == pygame.K_RETURN:
                        if selected == 0:
                            self.game_loop()
                            return
                        elif selected == 1:
                            self.current_user = None
                            self.current_user_id = None
                            self.main_menu()
                            return
                        elif selected == 2:
                            pygame.quit()
                            sys.exit()
                elif event.type == pygame.MOUSEMOTION:
                    for i, btn in enumerate(buttons):
                        btn.handle_event(event)
                        if btn.is_hovered:
                            selected = i
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    for i, btn in enumerate(buttons):
                        if btn.handle_event(event):
                            if i == 0:
                                self.game_loop()
                                return
                            elif i == 1:
                                self.current_user = None
                                self.current_user_id = None
                                self.main_menu()
                                return
                            elif i == 2:
                                pygame.quit()
                                sys.exit()

            self.clock.tick(60)

    def start_game(self):
        """开始游戏"""
        self.game_loop()


if __name__ == "__main__":
    game = SnakeGame()