import random  

SUITS = ["Spades", "Hearts", "Clubs", "Diamonds"]

SUIT_SYMBOLS = {"Spades": "\u2660", "Hearts": "\u2665", "Clubs": "\u2663", "Diamonds": "\u2666"}

SUIT_COLORS = {"Spades": "black", "Clubs": "black", "Hearts": "red", "Diamonds": "red"}

RANK_NAMES = {1: "A", 11: "J", 12: "Q", 13: "K"}

def rank_to_name(rank):

    return RANK_NAMES.get(rank, str(rank))

class Card:

    def __init__(self, suit, rank, face_up=False):
        self.suit = suit          
        self.rank = rank          
        self.face_up = face_up    

    def color(self):

        return SUIT_COLORS[self.suit]  

    def rank_name(self):

        return rank_to_name(self.rank)  

    def key(self):

        return self.rank_name() + self.suit[0]

    def flip(self):

        self.face_up = not self.face_up  

    def __str__(self):

        if not self.face_up:
            return "[?]"  
        return self.rank_name() + SUIT_SYMBOLS[self.suit]


def make_deck():

    deck = []
    for suit in SUITS:                    
        for rank in range(1, 14):         
            deck.append(Card(suit, rank))
    return deck


def shuffle_deck(deck):

    for i in range(len(deck) - 1, 0, -1):
        j = random.randint(0, i)                 
        deck[i], deck[j] = deck[j], deck[i]      
    return deck
