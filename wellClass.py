import random


class Well:
    def __init__(self, level=8000, capacity=10000, reg=300):

        if not isinstance(level, (int, float)):
            raise TypeError(f"Initial level must be a number, got {type(level).__name__}")
        if not isinstance(capacity, (int, float)):
            raise TypeError(f"Capacity must be a number, got {type(capacity).__name__}")
        if not isinstance(reg, (int, float)):
            raise TypeError(f"Regeneration must be a number, got {type(reg).__name__}")

        if capacity <= 0:
            raise ValueError("Capacity must be a positive number.")
        if level < 0:
            raise ValueError("Initial level cannot be negative.")
        if level > capacity:
            raise ValueError("Initial level cannot exceed capacity.")
        if reg < 0:
            raise ValueError("Regeneration cannot be negative.")


        self.level = level
        self.capacity = capacity
        self.reg = reg

    def randomize_order(self, members):
        ##Generates a list of orders without repeating based on the remaining members in the system
        new_orders = random.sample(range(1, len(members) + 1), len(members))
        ##Allows us to access both instance and index with enumerate
        for i, m in enumerate(members):
            m.order = new_orders[i]

        ##Sort members by new order
        members.sort(key=lambda m: m.order)

    def replenishment(self):
        ##Handle negative capacity
        if self.capacity < 0 or self.capacity == 0:
            raise ValueError("Capacity cannot be negative or zero.")

        ##Adds replenished water to the well capped at maximum capacity
        self.level = min(self.capacity, self.level + self.reg)

    def draw_water(self, members):
        ##Distributes water to members according to their order and behaviour
        ##Updates each member's water collected

        ##Sort by extraction order
        members.sort(key=lambda m: m.order)

        for m in members:
            ##If no water remains, then stop distributing
            if self.level <= 0:
                break

            ##Calculating attempted amount
            desired = m.need * m.behaviour_coef

            if self.level >= desired:
                ##Enough water available scenario
                m.water_collected = desired
                self.level-=desired

            elif self.level > m.need and self.level < desired:
                ##Enough water to statisfy only the need
                ##Take as much as available
                ##Exit threshold still not reached

                m.water_collected = m.need
                self.level -= m.need

            else:
                ##Not enough water
                m.water_collected = self.level
                self.level = 0



