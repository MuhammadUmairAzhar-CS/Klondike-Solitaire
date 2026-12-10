from PyQt5.QtWidgets import (QMainWindow, QWidget, QFrame, QVBoxLayout, QHBoxLayout, QPushButton,
                             QLabel, QButtonGroup, QMessageBox, QShortcut)
from PyQt5.QtCore import Qt, QRect, QTimer, pyqtSignal
from PyQt5.QtGui import QPainter, QColor, QPen, QFont, QKeySequence

from card import SUITS, SUIT_SYMBOLS
from game import Game

COLORS = {
    "paper": "#F3ECDD", "paper_dark": "#E6DCC3", "ink": "#1B1B1B", "muted": "#5F5A4C",
    "card": "#FFFDF6", "red": "#B91C1C", "black": "#1B1B1B",
    "back": "#B91C1C", "back_line": "#7F1212",
    "select": "#0F6B6B", "hint": "#1D4ED8", "error": "#B91C1C",
}

POSITIONS = {"stock": (0, 0), "waste": (1, 0),
             "F0": (3, 0), "F1": (4, 0), "F2": (5, 0), "F3": (6, 0)}
for _i in range(7):
    POSITIONS["T%d" % _i] = (_i, 1)

STYLE = """
QMainWindow, QWidget#root { background: #F3ECDD; }
QFrame#sidebar { background: #E6DCC3; border-right: 2px solid #1B1B1B; }
QFrame#ticker { background: #E6DCC3; border-top: 2px solid #1B1B1B; }
QLabel { color: #1B1B1B; }
QLabel#title { font-family: Georgia, serif; font-size: 32px; font-weight: 700; font-style: italic; }
QLabel#subtitle { color: #5F5A4C; font-size: 13px; }
QLabel#caption { color: #5F5A4C; font-size: 11px; font-weight: 700; }
QLabel#value { font-family: Georgia, serif; font-size: 32px; font-weight: 700; }
QLabel#tips { color: #5F5A4C; font-size: 12px; }
QLabel#note { font-size: 14px; }
QPushButton { background: #FFFDF6; color: #1B1B1B; border: 2px solid #1B1B1B; border-bottom-width: 4px;
              border-radius: 3px; padding: 10px 14px; min-height: 24px; font-size: 14px;
              font-weight: 700; text-align: left; }
QPushButton:hover { background: #F7E7B4; }
QPushButton:pressed { border-bottom-width: 2px; padding-top: 12px; background: #EBD793; }
QPushButton:focus { border-color: #0F6B6B; }
QPushButton:disabled { background: #EDE6D3; color: #8A8472; border-color: #B9B2A0; }
QPushButton#seg { text-align: center; border-bottom-width: 2px; padding: 10px 8px; }
QPushButton#seg:checked { background: #1B1B1B; color: #F3ECDD; }
"""


class BoardWidget(QWidget):

    message = pyqtSignal(str, bool)   
    changed = pyqtSignal()            
    new_requested = pyqtSignal()      

    def __init__(self, game):
        super().__init__()
        self.game = game
        self.selected = None          
        self.hint = None              
        self.flash = None             
        self.summary = ""             
        self.setMinimumSize(760, 520)

    #  layout maths
    def update_metrics(self):

        self.gap = max(8, int(self.width() * 0.015))
        self.margin = self.gap + 4
        self.card_w = (self.width() - 2 * self.margin - 6 * self.gap) // 7
        self.card_h = int(self.card_w * 1.4)

    def pile_origin(self, name):
        column, row = POSITIONS[name]
        x = self.margin + column * (self.card_w + self.gap)
        y = self.margin + row * (self.card_h + 2 * self.gap)
        return x, y

    def rects_for(self, name):

        x, y = self.pile_origin(name)
        cards = self.game.pile_cards(name)
        if name[0] != "T" or not cards:
            return [QRect(x, y, self.card_w, self.card_h)]
        down, up = self.card_h * 0.10, self.card_h * 0.24      
        available = self.height() - y - self.card_h - self.margin
        needed = sum(up if c.face_up else down for c in cards[:-1])
        scale = 1.0 if needed <= available or needed == 0 else max(0.3, available / needed)
        rects, offset = [], 0.0
        for card in cards:
            rects.append(QRect(x, int(y + offset), self.card_w, self.card_h))
            offset += (up if card.face_up else down) * scale
        return rects

    def hit_test(self, pos):

        self.update_metrics()
        for name in self.game.piles:
            rects = self.rects_for(name)
            for i in range(len(rects) - 1, -1, -1):             
                if rects[i].contains(pos):
                    return name, i
        return None

    #  painting
    def paintEvent(self, event):
        self.update_metrics()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor(COLORS["paper"]))
        self.draw_dots(painter)
        for name in self.game.piles:
            self.draw_pile(painter, name)
        for pile_index, color, style in ((self.selected, "select", Qt.SolidLine),
                                         (self.hint, "hint", Qt.DashLine)):
            if pile_index:
                name, index = pile_index
                for rect in self.rects_for(name)[index:]:
                    self.outline(painter, rect, COLORS[color], 5, style)
        if self.flash:
            self.outline(painter, self.rects_for(self.flash)[-1], COLORS["error"], 5, Qt.SolidLine)
        if self.game.won:
            self.draw_win(painter)
        painter.end()

    def draw_dots(self, painter):

        painter.setPen(QPen(QColor(27, 27, 27, 45), 2))
        for x in range(12, self.width(), 24):
            for y in range(12, self.height(), 24):
                painter.drawPoint(x, y)

    def draw_pile(self, painter, name):
        cards = self.game.pile_cards(name)
        rects = self.rects_for(name)
        if name == "stock":
            if cards:
                self.draw_back(painter, rects[0], len(cards))
            else:
                self.draw_slot(painter, rects[0], "\u21BB", 0.4)    
        elif name == "waste":
            if cards:
                self.draw_face(painter, cards[-1], rects[0])
            else:
                self.draw_slot(painter, rects[0], "WASTE", 0.15)
        elif name[0] == "F":
            if cards:
                self.draw_face(painter, cards[-1], rects[0])
            else:
                self.draw_slot(painter, rects[0], SUIT_SYMBOLS[SUITS[int(name[1])]], 0.4)
        else:
            if not cards:
                self.draw_slot(painter, rects[0], "K", 0.35)
            for card, rect in zip(cards, rects):               
                if card.face_up:
                    self.draw_face(painter, card, rect)
                else:
                    self.draw_back(painter, rect, 0)

    def set_font(self, painter, size, bold=False, italic=False):
        font = QFont("Georgia")                                
        font.setPixelSize(max(8, int(size)))
        font.setBold(bold)
        font.setItalic(italic)
        painter.setFont(font)

    def draw_shadow(self, painter, rect):

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(27, 27, 27, 90))
        painter.drawRoundedRect(rect.translated(3, 3), 4, 4)

    def draw_slot(self, painter, rect, text, size):
        painter.setPen(QPen(QColor(27, 27, 27, 150), 2, Qt.DashLine))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(rect, 4, 4)
        painter.setPen(QColor(COLORS["muted"]))
        self.set_font(painter, self.card_w * size, True)
        painter.drawText(rect, Qt.AlignCenter, text)

    def draw_back(self, painter, rect, count):
        self.draw_shadow(painter, rect)
        painter.setPen(QPen(QColor(COLORS["ink"]), 2))
        painter.setBrush(QColor(COLORS["back"]))
        painter.drawRoundedRect(rect, 4, 4)
        inner = rect.adjusted(7, 7, -7, -7)
        painter.save()
        painter.setClipRect(inner)                              
        painter.setPen(QPen(QColor(255, 255, 255, 70), 1))
        for offset in range(-inner.height(), inner.width(), 9):
            painter.drawLine(inner.left() + offset, inner.bottom(),
                             inner.left() + offset + inner.height(), inner.top())
        painter.restore()
        painter.setPen(QPen(QColor(COLORS["back_line"]), 2))
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(inner)
        if count > 0:                                           
            badge = QRect(0, 0, int(self.card_w * 0.5), int(self.card_w * 0.3))
            badge.moveCenter(rect.center())
            painter.setPen(QPen(QColor(COLORS["ink"]), 2))
            painter.setBrush(QColor(COLORS["card"]))
            painter.drawRoundedRect(badge, 3, 3)
            self.set_font(painter, self.card_w * 0.2, True)
            painter.drawText(badge, Qt.AlignCenter, str(count))

    def draw_face(self, painter, card, rect):
        self.draw_shadow(painter, rect)
        painter.setPen(QPen(QColor(COLORS["ink"]), 2))
        painter.setBrush(QColor(COLORS["card"]))
        painter.drawRoundedRect(rect, 4, 4)
        painter.setPen(QColor(COLORS[card.color()]))
        symbol = SUIT_SYMBOLS[card.suit]
        self.set_font(painter, self.card_w * 0.24, True)
        painter.drawText(rect.adjusted(7, 4, -7, -4), Qt.AlignTop | Qt.AlignLeft, card.rank_name() + symbol)
        self.set_font(painter, self.card_w * 0.5, False, card.rank > 10)
        centre_text = card.rank_name() if card.rank > 10 else symbol   
        painter.drawText(rect, Qt.AlignCenter, centre_text)

    def outline(self, painter, rect, color, width, style):
        painter.setPen(QPen(QColor(color), width, style))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(rect.adjusted(-3, -3, 3, 3), 6, 6)

    def draw_win(self, painter):
        painter.fillRect(self.rect(), QColor(27, 27, 27, 215))   
        left = self.margin * 3
        painter.setPen(QColor(COLORS["paper"]))
        self.set_font(painter, self.height() * 0.14, True, True)
        painter.drawText(QRect(left, int(self.height() * 0.22), self.width() - left, int(self.height() * 0.2)),
                         Qt.AlignLeft | Qt.AlignVCenter, "Cleared.")
        self.set_font(painter, 20)
        painter.drawText(QRect(left, int(self.height() * 0.45), self.width() - left, 40),
                         Qt.AlignLeft | Qt.AlignVCenter, self.summary)
        self.set_font(painter, 16, True)
        painter.drawText(QRect(left, int(self.height() * 0.45) + 56, self.width() - left, 40),
                         Qt.AlignLeft | Qt.AlignVCenter, "Click anywhere to deal a new game.")

    #  events
    def report(self, ok, text, pile):
        self.message.emit(text, not ok)
        if not ok:                                              
            self.flash = pile
            QTimer.singleShot(300, self.clear_flash)

    def clear_flash(self):
        self.flash = None
        self.update()

    def clear_hint(self):
        self.hint = None
        self.update()

    def finish(self):
        self.update()
        self.changed.emit()

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:                     
            return
        if self.game.won:                                       
            self.new_requested.emit()
            return
        self.hint = None
        try:
            self.handle_click(event.pos())
        except Exception as error:                              
            self.selected = None
            self.message.emit("Unexpected problem: %s" % error, True)
        self.finish()

    def handle_click(self, pos):
        hit = self.hit_test(pos)
        if hit is None:                                         
            self.selected = None
            return
        name, index = hit
        if name == "stock":                                    
            self.selected = None
            ok, text = self.game.draw()
            self.report(ok, text, name)
            return
        if self.selected is None:                               
            cards, error = self.game.get_movable(name, index)
            if error:
                self.report(False, error, name)
                return
            self.selected = (name, index)
            self.message.emit("Selected %s. Now click where it should go." % cards[0], False)
            return
        source, source_index = self.selected                    
        self.selected = None
        if source == name:
            self.message.emit("Selection cleared.", False)
            return
        ok, text = self.game.try_move(source, source_index, name)
        self.report(ok, text, name)

    def mouseDoubleClickEvent(self, event):
        if event.button() != Qt.LeftButton or self.game.won:
            return
        self.selected = None
        self.hint = None
        try:
            hit = self.hit_test(event.pos())
            if hit is not None:
                if hit[0] == "stock":
                    ok, text = self.game.draw()
                else:
                    ok, text = self.game.auto_to_foundation(hit[0])
                self.report(ok, text, hit[0])
        except Exception as error:
            self.message.emit("Unexpected problem: %s" % error, True)
        self.finish()

    #  actions called by the window
    def do_draw(self):
        self.selected = None
        self.hint = None
        ok, text = self.game.draw()
        self.report(ok, text, "stock")
        self.finish()

    def do_undo(self):
        self.selected = None
        self.hint = None
        ok, text = self.game.undo()
        self.report(ok, text, "waste")
        self.finish()

    def do_redo(self):
        self.selected = None
        self.hint = None
        ok, text = self.game.redo()
        self.report(ok, text, "waste")
        self.finish()

    def do_hint(self):
        self.selected = None
        text, source, index = self.game.find_hint()
        self.hint = (source, index) if source else None
        self.message.emit(text, False)
        QTimer.singleShot(2500, self.clear_hint)
        self.finish()

    def do_new_game(self, draw_count):
        self.selected = None
        self.hint = None
        self.game.new_game(draw_count)
        self.message.emit("New game dealt. Good luck!", False)
        self.finish()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Solitaire")
        self.setStyleSheet(STYLE)
        self.game = Game(1)
        self.board = BoardWidget(self.game)
        self.seconds = 0

        root = QWidget()
        root.setObjectName("root")
        outer = QHBoxLayout(root)                              
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self.build_sidebar())
        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)
        right.addWidget(self.board, 1)
        right.addWidget(self.build_ticker())
        outer.addLayout(right, 1)
        self.setCentralWidget(root)

        self.new_button.clicked.connect(self.on_new_game)
        self.undo_button.clicked.connect(self.board.do_undo)
        self.redo_button.clicked.connect(self.board.do_redo)
        self.hint_button.clicked.connect(self.board.do_hint)
        self.mode_group.buttonClicked.connect(self.on_mode_changed)
        self.board.message.connect(self.show_message)
        self.board.changed.connect(self.refresh)
        self.board.new_requested.connect(self.on_new_game)
        QShortcut(QKeySequence("Space"), self, activated=self.board.do_draw)   

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000)                                  
        self.show_message("Click a card to pick it up, then click its destination. Double-click sends a card home.", False)
        self.refresh()
        self.setMinimumSize(1000, 640)
        self.resize(1120, 740)

    # -uild parts
    def make_label(self, text, name):
        label = QLabel(text)
        label.setObjectName(name)
        label.setWordWrap(True)
        return label

    def make_button(self, text, shortcut, tip):
        button = QPushButton(text)
        button.setShortcut(shortcut)
        button.setToolTip(tip)
        button.setCursor(Qt.PointingHandCursor)
        return button

    def build_sidebar(self):
        bar = QFrame()
        bar.setObjectName("sidebar")
        bar.setFixedWidth(240)
        layout = QVBoxLayout(bar)
        layout.setContentsMargins(20, 24, 20, 20)
        layout.setSpacing(8)
        layout.addWidget(self.make_label("Solitaire", "title"))
        layout.addWidget(self.make_label("A game of patience", "subtitle"))
        layout.addSpacing(16)

        self.score_label = self.make_label("0", "value")        
        self.moves_label = self.make_label("0", "value")
        self.time_label = self.make_label("00:00", "value")
        for caption, value in (("SCORE", self.score_label), ("MOVES", self.moves_label), ("TIME", self.time_label)):
            layout.addWidget(self.make_label(caption, "caption"))
            layout.addWidget(value)
        layout.addSpacing(8)

        layout.addWidget(self.make_label("DRAW MODE", "caption"))
        mode_row = QHBoxLayout()
        mode_row.setSpacing(0)
        self.draw1_button = QPushButton("Draw 1")
        self.draw3_button = QPushButton("Draw 3")
        self.mode_group = QButtonGroup(self)                    
        self.mode_group.setExclusive(True)
        for button in (self.draw1_button, self.draw3_button):
            button.setObjectName("seg")
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            self.mode_group.addButton(button)
            mode_row.addWidget(button)
        self.draw1_button.setChecked(True)
        layout.addLayout(mode_row)
        layout.addSpacing(8)

        layout.addWidget(self.make_label("ACTIONS", "caption"))
        self.new_button = self.make_button("New game", "Ctrl+N", "Deal a new shuffled game (Ctrl+N)")
        self.undo_button = self.make_button("Undo", "Ctrl+Z", "Undo the last action (Ctrl+Z)")
        self.redo_button = self.make_button("Redo", "Ctrl+Y", "Redo the undone action (Ctrl+Y)")
        self.hint_button = self.make_button("Hint", "Ctrl+H", "Show a possible move (Ctrl+H)")
        for button in (self.new_button, self.undo_button, self.redo_button, self.hint_button):
            layout.addWidget(button)
        layout.addStretch(1)
        layout.addWidget(self.make_label("Ctrl+Z undo  \u00B7  Ctrl+Y redo\nCtrl+N new  \u00B7  Ctrl+H hint\nSpace draws a card", "tips"))
        return bar

    def build_ticker(self):
        strip = QFrame()
        strip.setObjectName("ticker")
        strip.setMinimumHeight(52)
        layout = QHBoxLayout(strip)
        layout.setContentsMargins(16, 8, 16, 8)
        layout.setSpacing(12)
        self.tag = QLabel()
        self.tag.setFixedWidth(112)
        self.tag.setAlignment(Qt.AlignCenter)
        self.note = self.make_label("", "note")
        layout.addWidget(self.tag)
        layout.addWidget(self.note, 1)
        return strip

    # updates
    def show_message(self, text, is_error):

        if is_error:
            self.tag.setText("NOT ALLOWED")
            self.tag.setStyleSheet("background:#B91C1C; color:#FFFFFF; font-weight:700; font-size:11px; padding:6px 0; border-radius:2px;")
        else:
            self.tag.setText("NOTE")
            self.tag.setStyleSheet("background:#1B1B1B; color:#F3ECDD; font-weight:700; font-size:11px; padding:6px 0; border-radius:2px;")
        self.note.setText(text)

    def format_time(self):
        return "%02d:%02d" % (self.seconds // 60, self.seconds % 60)

    def refresh(self):
        self.score_label.setText(str(self.game.score))
        self.moves_label.setText(str(self.game.moves))
        self.time_label.setText(self.format_time())
        self.undo_button.setEnabled(not self.game.undo_stack.is_empty())   # disabled = clearly not usable
        self.redo_button.setEnabled(not self.game.redo_stack.is_empty())
        if self.game.won:
            self.board.summary = "All 52 cards are home.   Score %d   \u00B7   Moves %d   \u00B7   Time %s" % (
                self.game.score, self.game.moves, self.format_time())
            self.show_message("You won! Click the board or press Ctrl+N to play again.", False)
            self.board.update()

    def tick(self):
        if not self.game.won:
            self.seconds += 1
            self.time_label.setText(self.format_time())

    #  actions
    def ask(self, text):
        answer = QMessageBox.question(self, "Please confirm", text, QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        return answer == QMessageBox.Yes

    def start_new(self, draw_count):
        self.seconds = 0
        self.board.do_new_game(draw_count)

    def on_new_game(self):
        if self.game.moves > 0 and not self.game.won:
            if not self.ask("Start a new game? Your current progress will be lost."):
                return                                          # escape route: the player can cancel
        self.start_new(self.game.draw_count)

    def on_mode_changed(self, button):
        new_count = 1 if button is self.draw1_button else 3
        if new_count == self.game.draw_count:
            return
        if self.game.moves > 0 and not self.game.won:
            if not self.ask("Changing the draw mode starts a new game. Continue?"):
                old_button = self.draw1_button if self.game.draw_count == 1 else self.draw3_button
                old_button.setChecked(True)                     # put the selector back
                return
        self.start_new(new_count)
