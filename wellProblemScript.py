import random
import matplotlib.pyplot as plt

from memberClass import Member
from wellClass import Well

import matplotlib.pyplot as plt
import numpy as np

import csv
import os
from datetime import datetime


initial_no_agents = 10

days = 70
members = []
cooperativeRatio = 0.5
shortfall_multiplier = 0.5
behaviour = ""
carrying_capacity = 100
exit_threshold = 2

enable_inflow = False  # Set to False to disable new members entering the system
daysBeforeNewEntry = 8
membersToEnter = 3

# --- STRESS EXTENSION TOGGLE ---
enable_stress_tracking = True  # Set to False to disable stress tracking

ini_water_level = 8000
max_capacity = 10000
regeneration = 300


##Making the method to generate single run data into files
def save_run_data(run_id, days_list, water_levels, remaining_members, avg_stress_levels, params, folder="simulation_outputs"):

    os.makedirs(folder, exist_ok=True)

    # Convert parameters to a short key-value format
    param_str = "_".join([f"{key}{value}" for key, value in params.items()])

    # Add unique timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    filename = f"{run_id}_{param_str}_{timestamp}.csv"

    full_path = os.path.join(folder, filename)

    with open(full_path, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["day", "water_level", "remaining_members", "avg_stress"])
        for d, w, m, s in zip(days_list, water_levels, remaining_members, avg_stress_levels):
            writer.writerow([d, w, m, s])

    print(f"Saved run {run_id} → {full_path}")


##Making the method to generate ensemble results into files
def save_ensemble_data(run_type, all_days, all_water, all_members, all_stress, params, folder="simulation_outputs"):
    """
    Save an ensemble of runs into a single CSV file.
    Adds a 'run_id' column to identify each simulation run.
    """

    os.makedirs(folder, exist_ok=True)

    # Parameter string
    param_str = "_".join([f"{key}{value}" for key, value in params.items()])

    # Unique timestamp for filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{run_type}_{param_str}_{timestamp}.csv"
    full_path = os.path.join(folder, filename)

    # Write CSV
    with open(full_path, "w", newline="") as file:
        writer = csv.writer(file)
        # Header
        writer.writerow(["run_id", "day", "water_level", "remaining_members", "avg_stress"])

        # Loop over all runs
        for run_idx, (days_list, water_levels, remaining_members, stress_levels) in enumerate(
            zip(all_days, all_water, all_members, all_stress), start=1):
            for d, w, m, s in zip(days_list, water_levels, remaining_members, stress_levels):
                writer.writerow([run_idx, d, w, m, s])

    print(f"Saved ensemble {run_type} → {full_path}")


##Creating household members
def create_members(initial_no_agents, coop_ratio, shortfall_multiplier=shortfall_multiplier, exit_threshold=exit_threshold):
    """
    Creates a list of Member agents with random 'need' values and cooperative/selfish behavior.
    """

    # Validate cooperative ratio (MUST be 0–1)
    if not isinstance(coop_ratio, (int, float)):
        raise TypeError(f"coop_ratio must be a number between 0 and 1, got {type(coop_ratio).__name__}")

    if not (0 <= coop_ratio <= 1):
        raise ValueError(f"coop_ratio must be between 0 and 1, got {coop_ratio}")

    # Validate carrying capacity
    if not isinstance(carrying_capacity, (int, float)) or carrying_capacity <= 0:
        raise ValueError("Capacity must be a positive number.")

    members = []

    for i in range(initial_no_agents):
        # Decide behaviour based on cooperative ratio
        behaviour = "cooperative" if random.random() < coop_ratio else "selfish"

        # Gaussian distribution for need (mean = 50, std = 10)
        need = random.gauss(50, 10)

        # Create and append new member
        members.append(Member(
            name=f"Member_{i + 1}",
            need=need,
            behaviour=behaviour,
            capacity=carrying_capacity,
            shortfall_multiplier=shortfall_multiplier,
            exit_threshold=exit_threshold
        ))

    return members


##Functionality to add new members (default 3) every 8 days as a model extension
def add_new_members(members, day, interval=daysBeforeNewEntry, n_new=membersToEnter, coop_ratio=cooperativeRatio, exit_threshold=exit_threshold):
    """
    Adds new members to the system every `interval` days.
    """

    # Validate coop_ratio
    if not isinstance(coop_ratio, (int, float)):
        raise TypeError(f"coop_ratio must be a number between 0 and 1, got {type(coop_ratio).__name__}")
    if not (0 <= coop_ratio <= 1):
        raise ValueError(f"coop_ratio must be between 0 and 1, got {coop_ratio}")

    # Validate carrying capacity
    if not isinstance(carrying_capacity, (int, float)) or carrying_capacity <= 0:
        raise ValueError("Capacity must be a positive number.")

    if day % interval == 0 and day != 0:  # skip day 0
        start_index = len(members)
        for i in range(n_new):
            behaviour = "cooperative" if random.random() < coop_ratio else "selfish"
            need = max(0, random.gauss(50, 10))
            members.append(Member(name=f"Agent {start_index + i + 1}", need=need, behaviour=behaviour, capacity=carrying_capacity, exit_threshold=exit_threshold))
        print(f"Added {n_new} new members on day {day + 1}")


##Simulation loop
def run_simulation(days, well, members, enable_stress=True):
    """Run one full simulation and return recorded water levels, member counts, and stress levels."""
    days_list = []
    water_levels = []
    remaining_members = []
    avg_stress_levels = []  # NEW: Track average stress per day

    ##Track negative need occurences
    negative_need_found = False
    negative_reports = []

    for day in range(days):
        print(f"\n--- Day {day + 1} ---")

        # Water regenerates at the beginning
        well.replenishment()

        # Generate random order without repeating
        well.randomize_order(members)

        # Adjust cooperative behaviour dynamically
        for m in members:
            if m.behaviour == "Cooperative" and well.level < m.need * 3:
                m.behaviour_coef = max(0.8, well.level / (3 * m.need))

        # Add new members if the feature is enabled
        if enable_inflow:
            add_new_members(members, day, interval=8, n_new=3, coop_ratio=cooperativeRatio)

        # Agents draw water
        well.draw_water(members)

        total_extracted = 0
        total_stress = 0  # NEW: Track total stress for averaging
        
        # Needs are updated
        for m in members:
            print(f"{m.name} order={m.order}, need={m.need:.1f}, collected={m.water_collected:.1f}, stress={m.stress}")
            total_extracted += m.water_collected
            total_stress += m.stress  # NEW: Accumulate stress
            
            # Pass stress tracking flag to update_need
            m.update_need(enable_stress_tracking=enable_stress)

            # NEW CHECK FOR NEGATIVE NEED
            if m.need < 0:
                negative_need_found = True
                msg = f"In run, day {day + 1}, member {m.name} had negative need: {m.need:.3f}"
                negative_reports.append(msg)
                print("⚠️ " + msg)

        # Check for exit after needs update
        for m in members[:]:  # iterate over a copy
            m.check_exit(members)

        # Daily stats
        if len(members) > 0:
            avg_extraction = total_extracted / len(members)
            avg_stress = total_stress / len(members)  # NEW: Calculate average stress
        else:
            avg_extraction = 0
            avg_stress = 0  # NEW: No members = no stress
            
        print(f"Average extraction: {avg_extraction:.1f}L")
        print(f"Average stress: {avg_stress:.1f}")  # NEW: Display average stress
        print(f"Water remaining: {well.level:.1f}L")
        print(f"Agents remaining: {len(members)}")

        # Record data for plotting
        days_list.append(day)
        water_levels.append(well.level)
        remaining_members.append(len(members))
        avg_stress_levels.append(avg_stress)  # NEW: Record stress

    ##Reporting final status for run
    if not negative_need_found:
        print("✅ There are no negative values assigned to member need across the simulation.")
    else:
        print("\n❌ Negative need values detected:")
        for r in negative_reports:
            print(r)

    return days_list, water_levels, remaining_members, avg_stress_levels, negative_reports


###Graph to display water level, members remaining, and stress over days
def plot_simulation_results(days_list, water_levels, remaining_members, avg_stress_levels, well, enable_stress=True):
    """
    Plot water level, number of remaining members, and average stress over time.
    """

    # Create the figure and first axis
    fig, ax1 = plt.subplots(figsize=(12, 6))

    # Show x-axis ticks every 4 days
    ax1.set_xticks(range(0, len(days_list) + 1, 4))

    # Set y-limits for the water level axis
    ax1.set_ylim(0, well.capacity)

    # Axis labels
    ax1.set_xlabel("Day")
    ax1.set_ylabel("Water Level (L)", color="blue")

    # Plot water level
    ax1.plot(days_list, water_levels, color="blue", linewidth=2, label="Water Level")
    ax1.tick_params(axis='y', labelcolor="blue")

    # Add second y-axis for members
    ax2 = ax1.twinx()
    ax2.set_ylabel("Members Remaining", color="green")
    ax2.plot(days_list, remaining_members, color="green", linewidth=2, label="Members Remaining")
    ax2.tick_params(axis='y', labelcolor="green")

    # --- STRESS EXTENSION: Add third y-axis for stress ---
    if enable_stress:
        ax3 = ax1.twinx()
        # Offset the third axis to the right
        ax3.spines['right'].set_position(('outward', 60))
        ax3.set_ylabel("Average Stress", color="red")
        ax3.plot(days_list, avg_stress_levels, color="red", linewidth=2, label="Average Stress", linestyle='--')
        ax3.tick_params(axis='y', labelcolor="red")

    # Add title and grid
    plt.title("Water Level, Members, and Stress Over Time")
    plt.grid(True, linestyle="--", alpha=0.6)
    
    # Combine all legends
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    if enable_stress:
        lines3, labels3 = ax3.get_legend_handles_labels()
        fig.legend(lines1 + lines2 + lines3, labels1 + labels2 + labels3, loc="upper right", bbox_to_anchor=(0.95, 0.95))
    else:
        fig.legend(lines1 + lines2, labels1 + labels2, loc="upper right", bbox_to_anchor=(0.9, 0.9))

    # Display the plot
    plt.tight_layout()
    plt.show()


###Graph to visualise members ensemble:
def plot_members_ensemble(all_runs, days, title="Number of Members Over Time (Multiple Runs)"):
    """
    Plots multiple simulation runs of member counts and their mean + std deviation.
    """

    # Ensure input is a NumPy array
    all_runs = np.array(all_runs)

    # Compute mean and standard deviation
    mean_members = np.mean(all_runs, axis=0)
    std_members = np.std(all_runs, axis=0)

    # --- Plotting ---
    plt.figure(figsize=(10, 6))

    # Plot each individual run in light gray
    for run in all_runs:
        plt.plot(run, color='lightgray', linewidth=1, alpha=0.6)

    # Plot mean line in bold blue
    plt.plot(mean_members, color='blue', linewidth=3, label='Mean over runs')

    # Shaded area for ±1 std deviation
    plt.fill_between(range(days),
                     mean_members - std_members,
                     mean_members + std_members,
                     color='blue', alpha=0.2)

    # Labels and title
    plt.title(title)
    plt.xlabel("Day")
    plt.ylabel("Number of Members")
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.show()


##Graph to visualise water level ensemble:
def plot_water_ensemble(all_runs, days, title="Water Level in the Well Over Time (Multiple Runs)"):
    """
    Plots multiple simulation runs of water levels and their mean + std deviation.
    """

    # Ensure input is a NumPy array
    all_runs = np.array(all_runs)

    # Compute mean and standard deviation across runs
    mean_levels = np.mean(all_runs, axis=0)
    std_levels = np.std(all_runs, axis=0)

    # --- Plotting ---
    plt.figure(figsize=(10, 6))

    # Plot each individual run in light gray
    for run in all_runs:
        plt.plot(run, color='lightgray', linewidth=1, alpha=0.6)

    # Plot mean line in bold blue
    plt.plot(mean_levels, color='blue', linewidth=3, label='Mean Water Level')

    # Add shaded area for ±1 std deviation
    plt.fill_between(range(days),
                     mean_levels - std_levels,
                     mean_levels + std_levels,
                     color='blue', alpha=0.2)

    # Labels and title
    plt.title(title)
    plt.xlabel("Day")
    plt.ylabel("Water Level (Liters)")
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.show()


# --- NEW: Graph to visualize stress ensemble ---
def plot_stress_ensemble(all_runs, days, title="Average Stress Over Time (Multiple Runs)"):
    """
    Plots multiple simulation runs of average stress and their mean + std deviation.
    """

    # Ensure input is a NumPy array
    all_runs = np.array(all_runs)

    # Compute mean and standard deviation across runs
    mean_stress = np.mean(all_runs, axis=0)
    std_stress = np.std(all_runs, axis=0)

    # --- Plotting ---
    plt.figure(figsize=(10, 6))

    # Plot each individual run in light gray
    for run in all_runs:
        plt.plot(run, color='lightcoral', linewidth=1, alpha=0.6)

    # Plot mean line in bold red
    plt.plot(mean_stress, color='red', linewidth=3, label='Mean Stress Level')

    # Add shaded area for ±1 std deviation
    plt.fill_between(range(days),
                     mean_stress - std_stress,
                     mean_stress + std_stress,
                     color='red', alpha=0.2)

    # Labels and title
    plt.title(title)
    plt.xlabel("Day")
    plt.ylabel("Average Stress")
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.show()


##Call the methods for visualization based on string parsed by the user
def choose_visualization():
    """
    Ask the user which visualization they want,
    then automatically run the right number of simulations and show the plot.
    """

    while True:
        print("\n=== Visualization Menu ===")
        print("1 → Single Run: Water vs Members vs Stress over Time")
        print("2 → Multiple Runs: Members Ensemble")
        print("3 → Multiple Runs: Water Ensemble")
        print("4 → Multiple Runs: Stress Ensemble")  # NEW OPTION

        # ----- Handle user input only -----
        try:
            choice = int(input("\nEnter your choice (1, 2, 3, or 4): "))
        except ValueError:
            print("❌ Please enter a valid integer (1, 2, 3, or 4).")
            continue

        if choice not in [1, 2, 3, 4]:
            print("❌ Invalid choice. Please enter 1, 2, 3, or 4.")
            continue

        # ----- User input is valid, now run simulation -----
        try:
            if choice == 1:
                print("\nRunning single simulation...")

                well = Well(level=ini_water_level, capacity=max_capacity, reg=regeneration)
                members = create_members(initial_no_agents, coop_ratio=cooperativeRatio, shortfall_multiplier=shortfall_multiplier)

                days_list, water_levels, remaining_members, avg_stress_levels, negative_reports = run_simulation(
                    days, well, members, enable_stress=enable_stress_tracking)

                if negative_reports:
                    print("\n❌ Negative need values detected in this run:")
                    for msg in negative_reports:
                        print(msg)
                else:
                    print("\n✅ No negative need values detected in this single run.")

                params = {
                    "agents": initial_no_agents,
                    "coop": cooperativeRatio,
                    "regen": well.reg,
                    "initial_lev": ini_water_level,
                    "stress": "on" if enable_stress_tracking else "off"
                }

                save_run_data(f"SingleRun_", days_list, water_levels, remaining_members, avg_stress_levels, params, folder="single_runs")
                plot_simulation_results(days_list, water_levels, remaining_members, avg_stress_levels, well, enable_stress=enable_stress_tracking)

            else:
                n_runs = 1000
                all_runs_water = []
                all_runs_members = []
                all_runs_stress = []  # NEW: Track stress across runs

                ##Tracking negative need across the entire ensemble
                all_negative_reports = []
                any_negative_found = False

                print(f"\nRunning {n_runs} simulation runs for ensemble plotting...")

                for run in range(n_runs):
                    print(f"\n===== Simulation Run {run + 1} =====")
                    well = Well(level=ini_water_level, capacity=max_capacity, reg=regeneration)
                    members = create_members(initial_no_agents, coop_ratio=cooperativeRatio, shortfall_multiplier=shortfall_multiplier)

                    _, water_levels, remaining_members, stress_levels, neg_reports = run_simulation(
                        days, well, members, enable_stress=enable_stress_tracking)

                    if neg_reports:
                        any_negative_found = True
                        tagged = [f"Run {run + 1}: {msg}" for msg in neg_reports]
                        all_negative_reports.extend(tagged)

                    all_runs_water.append(water_levels)
                    all_runs_members.append(remaining_members)
                    all_runs_stress.append(stress_levels)  # NEW: Store stress data

                if not any_negative_found:
                    print("\n✅ No negative need values detected across the entire ensemble.")
                else:
                    print("\n❌ Negative need values detected across the ensemble:")
                    for msg in all_negative_reports:
                        print(msg)

                params = {
                    "agents": initial_no_agents,
                    "coop": cooperativeRatio,
                    "regen": regeneration,
                    "initial_lev": ini_water_level,
                    "stress": "on" if enable_stress_tracking else "off"
                }

                if choice == 2:
                    save_ensemble_data(
                        "MembersEnsemble",
                        all_days=[list(range(days))] * n_runs,
                        all_water=all_runs_water,
                        all_members=all_runs_members,
                        all_stress=all_runs_stress,
                        params=params,
                        folder="ensemble_runs"
                    )
                    plot_members_ensemble(all_runs_members, days)
                elif choice == 3:
                    save_ensemble_data(
                        "WaterEnsemble",
                        all_days=[list(range(days))] * n_runs,
                        all_water=all_runs_water,
                        all_members=all_runs_members,
                        all_stress=all_runs_stress,
                        params=params,
                        folder="ensemble_runs"
                    )
                    plot_water_ensemble(all_runs_water, days)
                else:  # choice == 4
                    save_ensemble_data(
                        "StressEnsemble",
                        all_days=[list(range(days))] * n_runs,
                        all_water=all_runs_water,
                        all_members=all_runs_members,
                        all_stress=all_runs_stress,
                        params=params,
                        folder="ensemble_runs"
                    )
                    plot_stress_ensemble(all_runs_stress, days)

        except ValueError as e:
            print("Simulation aborted due to invalid well settings:")
            print(e)
            return

        break

choose_visualization()