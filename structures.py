class Stack:

    def __init__(self):
        self.items = []  

    def push(self, item):
        self.items.append(item)  

    def pop(self):
        if self.is_empty():
            return None  
        return self.items.pop()  

    def peek(self):
        if self.is_empty():
            return None
        return self.items[-1] 

    def is_empty(self):
        return len(self.items) == 0

    def size(self):
        return len(self.items)

    def clear(self):
        self.items = []

    def to_list(self):
        return list(self.items)  
    
class Queue:

    def __init__(self):
        self.items = [] 
         
    def enqueue(self, item):
        self.items.append(item)  

    def dequeue(self):
        if self.is_empty():
            return None
        return self.items.pop(0)  

    def push_front(self, item):
        self.items.insert(0, item)

    def is_empty(self):
        return len(self.items) == 0

    def size(self):
        return len(self.items)

    def clear(self):
        self.items = []

    def to_list(self):
        return list(self.items)  

class Node:

    def __init__(self, card):
        self.card = card
        self.next = None 

class LinkedList:

    def __init__(self):
        self.head = None  
        self.count = 0    

    def append(self, card):
        node = Node(card)
        if self.head is None:
            self.head = node         
        else:
            current = self.head
            while current.next is not None:   
                current = current.next
            current.next = node               
        self.count += 1

    def peek(self):
        if self.head is None:
            return None
        current = self.head
        while current.next is not None:       
            current = current.next
        return current.card

    def split_from(self, index):

        if index < 0 or index >= self.count:
            return []                         
        if index == 0:
            first = self.head                  
            self.head = None
        else:
            previous = self.head
            for _ in range(index - 1):         
                previous = previous.next
            first = previous.next             
            previous.next = None              
        removed = []
        current = first
        while current is not None:             
            removed.append(current.card)
            current = current.next
        self.count = index                     
        return removed

    def pop(self):
        removed = self.split_from(self.count - 1)  
        if not removed:
            return None
        return removed[0]

    def is_empty(self):
        return self.count == 0

    def size(self):
        return self.count

    def to_list(self):
        cards = []
        current = self.head
        while current is not None:             
            cards.append(current.card)
            current = current.next
        return cards
