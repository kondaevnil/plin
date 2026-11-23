"""Fixed-capacity ring buffer with oldest-entry eviction."""


class RingBuffer:
    def __init__(self, capacity):
        self.capacity = capacity
        self.items = []

    def append(self, item):
        self.items.append(item)
        if len(self.items) > self.capacity:
            self.items.pop(0)

    def latest(self, count):
        return self.items[-count:]
