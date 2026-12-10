from card import SUITS, SUIT_SYMBOLS, rank_to_name, make_deck, shuffle_deck
from structures import Stack, Queue, LinkedList

POINTS = {"to_foundation": 10, "waste_to_tableau": 5, "turn_up": 5,
          "foundation_to_tableau": -15, "recycle": -10}

SUIT_TO_FOUNDATION = {"Spades": "F0", "Hearts": "F1", "Clubs": "F2", "Diamonds": "F3"}

PILE_LABELS = {"stock": "the stock", "waste": "the waste"}
for number in range(7):
    PILE_LABELS["T%d" % number] = "column %d" % (number + 1)
for number in range(4):
    PILE_LABELS["F%d" % number] = "the %s foundation" % SUITS[number]


class Move:

    def __init__(self, kind, source=None, dest=None, cards=None, index=0,
                 flipped=False, score=0, count=0):
        self.kind = kind            
        self.source = source        
        self.dest = dest            
        self.cards = cards or []    
        self.index = index          
        self.flipped = flipped      
        self.score = score          
        self.applied_score = 0     
        self.count = count          


class Game:
    def __init__(self, draw_count=1):
        self.new_game(draw_count)

    def new_game(self, draw_count=None):
        if draw_count in (1, 3):                 
            self.draw_count = draw_count
        elif not hasattr(self, "draw_count"):
            self.draw_count = 1                  

        self.tableau = [LinkedList() for _ in range(7)]
        self.foundations = [Stack() for _ in range(4)]
        self.stock = Queue()   
        self.waste = Stack()   

        self.tableau_names = ["T%d" % i for i in range(7)]
        self.foundation_names = ["F%d" % i for i in range(4)]

        self.piles = {"stock": self.stock, "waste": self.waste}
        for i in range(7):
            self.piles["T%d" % i] = self.tableau[i]
        for i in range(4):
            self.piles["F%d" % i] = self.foundations[i]

        deck = shuffle_deck(make_deck())        
        position = 0                             
        for column in range(7):                  
            for row in range(column + 1):
                card = deck[position]
                position += 1
                card.face_up = (row == column)   
                self.tableau[column].append(card)
        while position < 52:                     
            deck[position].face_up = False
            self.stock.enqueue(deck[position])
            position += 1

        self.undo_stack = Stack()   
        self.redo_stack = Stack()   
        self.score = 0
        self.moves = 0
        self.won = False
        self.locations = {}         
        self._update_locations()

    # helper
    def pile_cards(self, name):
        return self.piles[name].to_list()        

    def _update_locations(self):
        self.locations = {}
        for name in self.piles:
            for card in self.pile_cards(name):
                self.locations[card.key()] = (name, card.face_up)

    def _check_win(self):
        self.won = all(pile.size() == 13 for pile in self.foundations)

    # validation
    def get_movable(self, name, index):

        if name not in self.piles:
            return [], "That is not a pile."
        if name == "stock":
            return [], "Click the stock to draw a card."
        cards = self.pile_cards(name)
        if not cards:
            return [], "That pile is empty."
        if name[0] == "T":                                   
            if index < 0 or index >= len(cards):
                return [], "There is no card there."
            if not cards[index].face_up:
                return [], "That card is face down and cannot be moved."
            return cards[index:], ""                        
        return [cards[-1]], ""                               

    def can_place(self, cards, dest):

        first = cards[0]                                     
        if dest[0] == "F":                                   
            if len(cards) > 1:
                return False, "Only one card at a time can go to a foundation."
            suit = SUITS[int(dest[1])]
            if first.suit != suit:
                return False, "That foundation is for %s." % suit
            needed = self.piles[dest].size() + 1
            if first.rank != needed:
                return False, "That foundation needs the %s of %s next." % (rank_to_name(needed), suit)
            return True, ""
        if dest[0] == "T":                                   
            top = self.piles[dest].peek()
            if top is None:                                  
                if first.rank != 13:
                    return False, "Only a King can go on an empty column."
                return True, ""
            if first.color() == top.color():
                return False, "Colours must alternate (red on black, black on red)."
            if first.rank != top.rank - 1:
                return False, "The card must be exactly one rank lower than %s." % top
            return True, ""
        return False, "Cards cannot be placed on the stock or the waste."

    #  moves
    def try_move(self, source, index, dest):

        if self.won:
            return False, "The game is already won. Start a new game."
        if source not in self.piles or dest not in self.piles:
            return False, "That is not a pile."
        if source == dest:
            return False, "Choose a different pile to move to."
        cards, error = self.get_movable(source, index)
        if error:
            return False, error
        where = self.locations.get(cards[0].key())           
        if where is None or where[0] != source:
            return False, "Internal check failed: that card is not in that pile."
        ok, message = self.can_place(cards, dest)
        if not ok:
            return False, message

        start = len(self.pile_cards(source)) - len(cards)    
        below = self.pile_cards(source)[start - 1] if start > 0 else None
        flipped = source[0] == "T" and below is not None and not below.face_up

        score = 0                                         
        if source[0] == "F":
            score += POINTS["foundation_to_tableau"]
        elif dest[0] == "F":
            score += POINTS["to_foundation"]
        elif source == "waste":
            score += POINTS["waste_to_tableau"]
        if flipped:
            score += POINTS["turn_up"]

        move = Move("move", source, dest, cards, start, flipped, score)
        self._do(move)
        return True, "Moved %s to %s." % (cards[0], PILE_LABELS[dest])

    def auto_to_foundation(self, source):

        if source not in self.piles or source == "stock" or source[0] == "F":
            return False, "Double-click a card in the waste or in a column."
        cards = self.pile_cards(source)
        if not cards:
            return False, "That pile is empty."
        top = cards[-1]
        return self.try_move(source, len(cards) - 1, SUIT_TO_FOUNDATION[top.suit])

    def draw(self):

        if self.won:
            return False, "The game is already won. Start a new game."
        if self.stock.is_empty():
            if self.waste.is_empty():
                return False, "The stock and the waste are both empty - nothing to draw."
            move = Move("recycle", count=self.waste.size(), score=POINTS["recycle"])
        else:
            move = Move("draw", count=min(self.draw_count, self.stock.size()))
        self._do(move)
        return True, self.describe(move)

    def _do(self, move):

        self._apply(move)
        self.undo_stack.push(move)     
        self.redo_stack.clear()        
        self.moves += 1
        self._update_locations()
        self._check_win()

    # apply / reverse

    def _remove(self, name, index):
        pile = self.piles[name]
        if name[0] == "T":
            return pile.split_from(index)    
        return [pile.pop()]                  

    def _add(self, name, cards):
        pile = self.piles[name]
        for card in cards:
            if name[0] == "T":
                pile.append(card)            
            else:
                pile.push(card)              

    def _apply(self, move):
        """Do the action described by `move`. Used by a new move AND by redo."""
        if move.kind == "move":
            self._remove(move.source, move.index)
            self._add(move.dest, move.cards)
            if move.flipped:
                self.piles[move.source].peek().face_up = True  
        elif move.kind == "draw":
            for _ in range(move.count):
                card = self.stock.dequeue()                      
                card.face_up = True
                self.waste.push(card)                            
        elif move.kind == "recycle":
            for card in self.waste.to_list():                   
                card.face_up = False
                self.stock.enqueue(card)
            self.waste.clear()
        before = self.score
        self.score = max(0, self.score + move.score)             
        move.applied_score = self.score - before

    def _reverse(self, move):
        """Exactly undo `_apply`."""
        if move.kind == "move":
            if move.flipped:
                self.piles[move.source].peek().face_up = False   
            dest_start = self.piles[move.dest].size() - len(move.cards)
            self._remove(move.dest, dest_start)                 
            self._add(move.source, move.cards)                  
        elif move.kind == "draw":
            for _ in range(move.count):
                card = self.waste.pop()
                card.face_up = False
                self.stock.push_front(card)                      
        elif move.kind == "recycle":
            while not self.stock.is_empty():
                card = self.stock.dequeue()
                card.face_up = True
                self.waste.push(card)
        self.score -= move.applied_score

    def undo(self):
        if self.undo_stack.is_empty():
            return False, "Nothing to undo."
        move = self.undo_stack.pop()        
        self._reverse(move)
        self.redo_stack.push(move)         
        self.moves = max(0, self.moves - 1)
        self._update_locations()
        self._check_win()
        return True, "Undid: " + self.describe(move)

    def redo(self):
        if self.redo_stack.is_empty():
            return False, "Nothing to redo."
        move = self.redo_stack.pop()
        self._apply(move)
        self.undo_stack.push(move)
        self.moves += 1
        self._update_locations()
        self._check_win()
        return True, "Redid: " + self.describe(move)

    def describe(self, move):
        if move.kind == "move":
            return "moved %s from %s to %s" % (move.cards[0], PILE_LABELS[move.source], PILE_LABELS[move.dest])
        if move.kind == "draw":
            return "drew %d card(s) from the stock" % move.count
        return "recycled the waste back into the stock"

    #  hint
    def find_hint(self):

        if self.won:
            return "You have already won!", None, 0
        candidates = []                                    
        if not self.waste.is_empty():
            candidates.append(("waste", self.waste.size() - 1))
        for name in self.tableau_names:
            for i, card in enumerate(self.pile_cards(name)):
                if card.face_up:
                    candidates.append((name, i))
        destinations = self.foundation_names + self.tableau_names   
        for source, index in candidates:
            cards, _ = self.get_movable(source, index)
            if source[0] == "T" and index == 0 and cards[0].rank == 13:
                continue                                    
            for dest in destinations:
                if dest != source and self.can_place(cards, dest)[0]:
                    text = "Hint: move %s from %s to %s." % (cards[0], PILE_LABELS[source], PILE_LABELS[dest])
                    return text, source, index
        if not self.stock.is_empty() or not self.waste.is_empty():
            return "Hint: no card can move - click the stock to draw.", None, 0
        return "No moves left. Try undo or start a new game.", None, 0
