import random

class Member:
    ##Agent parameters
    def __init__(self, name, need, behaviour, order=0, capacity=100, shortfall_multiplier=0.5, exit_threshold=2):
        # --- Validate shortfall multiplier ---
        if not isinstance(shortfall_multiplier, (int, float)):
            raise TypeError(
                f"Shortfall multiplier must be a number between 0 and 1, got {type(shortfall_multiplier).__name__}"
            )
        if not (0 <= shortfall_multiplier <= 1):
            raise ValueError(
                f"Shortfall multiplier must be between 0 and 1, got {shortfall_multiplier}"
            )

        # --- Validate capacity ---
        if not isinstance(capacity, (int, float)):
            raise TypeError(f"Capacity must be a number, got {type(capacity).__name__}")
        if capacity <= 0:
            raise ValueError("Agent carrying capacity must be a positive number.")
        self.capacity = capacity

        # Validate exit threshold immediately
        if not isinstance(exit_threshold, int):
            raise TypeError(f"Exit threshold must be an integer, got {type(exit_threshold).__name__}")
        if exit_threshold < 0:
            raise ValueError("Exit threshold cannot be negative.")

        # Normal attributes
        self.name = name
        self.need = need
        self.behaviour = behaviour
        self.behaviour_coef = 1.0 if self.behaviour == "cooperative" else 1.2
        self.order = order
        self.capacity = capacity
        self.water_collected = 0
        self.days_unmet = 0
        self.shortfall_multiplier = shortfall_multiplier
        self.exit_threshold = exit_threshold
        
        # --- STRESS EXTENSION ---
        self.stress = 0  # Initialize stress level at 0

    def __repr__(self):
        return (f"{self.name}(need={self.need:.1f}, behaviour={self.behaviour}, order={self.order} "
                f"capacity={self.capacity}, water_collected={self.water_collected}, "
                f"days_unmet={self.days_unmet}, stress={self.stress}, shortfall_mult={self.shortfall_multiplier})")

    ##Added the parameter shortfall multiplier to make it adjustable
    def update_need(self, enable_stress_tracking=True):
        # Check unmet need
        if self.water_collected < self.need:
            self.days_unmet += 1
            
            # --- STRESS EXTENSION ---
            # Increment stress if tracking is enabled and need was not met
            if enable_stress_tracking:
                self.stress += 1
        else:
            self.days_unmet = 0
            # Note: stress does NOT reset - it accumulates indefinitely

        # Shortfall
        unmet = max(0, self.need - self.water_collected)

        if unmet > 0:
            # Use the stored multiplier
            self.need += self.shortfall_multiplier * unmet

            # Apply capacity cap
            self.need = min(self.need, self.capacity)

        # Reset daily water
        self.water_collected = 0

    def check_exit(self, members_list):
        ##Checks if this member has not met its water need for n consecutive days
        ##If so it removes that member from the list

        if self.days_unmet >= self.exit_threshold:
            print(f"Member {self.order} is leaving the system (unmet needs for {self.days_unmet} days, final stress: {self.stress}).")
            members_list.remove(self)