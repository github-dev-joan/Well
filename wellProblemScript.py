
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

enable_inflow = True  # Set to False to disable new members entering the system
daysBeforeNewEntry = 8
membersToEnter = 3

ini_water_level = 8000
max_capacity = 10000
regeneration = 300







##Making the method to generate single run data into files
def save_run_data(run_id, days_list, water_levels, remaining_members, params, folder="simulation_outputs"):

    os.makedirs(folder, exist_ok=True)

    # Convert parameters to a short key-value format
    param_str = "_".join([f"{key}{value}" for key, value in params.items()])

    # Add unique timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Example filename:
    # runSingleRun_agents10_coop0.5_reg300_initial8000_20251119_143202.csv
    filename = f"{run_id}_{param_str}_{timestamp}.csv"

    full_path = os.path.join(folder, filename)

    with open(full_path, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["day", "water_level", "remaining_members"])
        for d, w, m in zip(days_list, water_levels, remaining_members):
            writer.writerow([d, w, m])

    print(f"Saved run {run_id} → {full_path}")



##Making the method to generate ensemble results into files
def save_ensemble_data(run_type, all_days, all_water, all_members, params, folder="simulation_outputs"):
    """
    Save an ensemble of runs into a single CSV file.
    Adds a 'run_id' column to identify each simulation run.

    Parameters
    ----------
    run_type : str
        e.g., "MembersEnsemble" or "WaterEnsemble"
    all_days : list of lists
        Each inner list is days_list for one run
    all_water : list of lists
        Each inner list is water_levels for one run
    all_members : list of lists
        Each inner list is remaining_members for one run
    params : dict
        Simulation parameters for naming
    folder : str
        Output folder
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
        writer.writerow(["run_id", "day", "water_level", "remaining_members"])

        # Loop over all runs
        for run_idx, (days_list, water_levels, remaining_members) in enumerate(zip(all_days, all_water, all_members),
                                                                               start=1):
            for d, w, m in zip(days_list, water_levels, remaining_members):
                writer.writerow([run_idx, d, w, m])

    print(f"Saved ensemble {run_type} → {full_path}")

##Creating household members
def create_members(initial_no_agents, coop_ratio, shortfall_multiplier = shortfall_multiplier, exit_threshold = exit_threshold):
    """
    Creates a list of Member agents with random 'need' values and cooperative/selfish behavior.

    Parameters
    ----------
    initial_no_agents : int
        Number of agents to create.
    coop_ratio : float
        Fraction of agents that will be cooperative (0.0 to 1.0).

    Returns
    -------
    list
        A list of Member objects.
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
            capacity = carrying_capacity,
            shortfall_multiplier=shortfall_multiplier,
            exit_threshold= exit_threshold
        ))

    return members




##Functionality to add new members (default 3) every 8 days as a model extension
def add_new_members(members, day, interval=daysBeforeNewEntry, n_new=membersToEnter, coop_ratio=cooperativeRatio, exit_threshold = exit_threshold):
    """
    Adds new members to the system every `interval` days.

    Parameters
    ----------
    members : list
        Current list of Member objects.
    day : int
        Current day of simulation.
    interval : int
        Add new members every `interval` days (default 8).
    n_new : int
        Number of new members to add each interval (default 3).
    coop_ratio : float
        Fraction of new members that will be cooperative (default 0.5).

    Returns
    -------
    None
        Modifies the `members` list in place.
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
def run_simulation(days, well, members):
    """Run one full simulation and return recorded water levels and member counts."""
    days_list = []
    water_levels = []
    remaining_members = []

    ##Track negative need occurences
    negative_need_found = False
    negative_reports = [] ##Store messages for later printing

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
        # Needs are updated
        for m in members:
            print(f"{m.name} order={m.order}, need={m.need:.1f}, collected={m.water_collected:.1f}")
            total_extracted += m.water_collected
            m.update_need()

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
        else:
            avg_extraction = 0
        print(f"Average extraction: {avg_extraction:.1f}L")
        print(f"Water remaining: {well.level:.1f}L")
        print(f"Agents remaining: {len(members)}")

        # Record data for plotting
        days_list.append(day)
        water_levels.append(well.level)
        remaining_members.append(len(members))

        ##Reporting final status for run
        if not negative_need_found:
            print("✅ There are no negative values assigned to member need across the simulation.")
        else:
            print("\n❌ Negative need values detected:")
            for r in negative_reports:
                print(r)

    return days_list, water_levels, remaining_members, negative_reports




###Graph to display water level and members remaining over days(iterations)

def plot_simulation_results(days_list, water_levels, remaining_members, well):
    """
    Plot water level and number of remaining members over time.

    Parameters:
    -----------
    days_list : list[int]
        Days or iterations (x-axis)
    water_levels : list[float]
        Water level in the well each day
    remaining_members : list[int]
        Number of active agents each day
    well_capacity : float
        Maximum well capacity (used for y-axis scaling)
    """

    # Create the figure and first axis
    fig, ax1 = plt.subplots(figsize=(10, 6))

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

    # Add title, grid, legend
    plt.title("Water Level and Members Over Time")
    plt.grid(True, linestyle="--", alpha=0.6)
    fig.legend(loc="upper right", bbox_to_anchor=(0.9, 0.9))

    # Display the plot
    plt.show()


###Graph to visualise members ensemble :

def plot_members_ensemble(all_runs, days, title="Number of Members Over Time (Multiple Runs)"):
    """
    Plots multiple simulation runs of member counts and their mean + std deviation.

    Parameters
    ----------
    all_runs : list[list[float]] or np.ndarray
        Each inner list or row represents one simulation run (member count per day).
    days : int
        Number of simulated days (used for x-axis range).
    title : str, optional
        Title of the plot (default: 'Number of Members Over Time (Multiple Runs)')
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

    Parameters
    ----------
    all_runs : list[list[float]] or np.ndarray
        Each inner list or row represents one simulation run (water level per day).
    days : int
        Number of simulated days (used for x-axis range).
    title : str, optional
        Title of the plot (default: 'Water Level in the Well Over Time (Multiple Runs)')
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




##Call the methods for visualization based on string parsed by the user

def choose_visualization():
    """
    Ask the user which visualization they want,
    then automatically run the right number of simulations and show the plot.
    """

    while True:
        print("\n=== Visualization Menu ===")
        print("1 → Single Run: Water vs Members over Time")
        print("2 → Multiple Runs: Members Ensemble")
        print("3 → Multiple Runs: Water Ensemble")

        # ----- Handle user input only -----
        try:
            choice = int(input("\nEnter your choice (1, 2, or 3): "))
        except ValueError:
            print("❌ Please enter a valid integer (1, 2, or 3).")
            continue  # reprompt

        if choice not in [1, 2, 3]:
            print("❌ Invalid choice. Please enter 1, 2, or 3.")
            continue  # reprompt

        # ----- User input is valid, now run simulation -----
        try:
            if choice == 1:
                print("\nRunning single simulation...")

                # Well creation may raise ValueError if parameters invalid
                well = Well(level=ini_water_level, capacity=max_capacity, reg=regeneration)
                members = create_members(initial_no_agents, coop_ratio=cooperativeRatio, shortfall_multiplier= shortfall_multiplier)

                days_list, water_levels, remaining_members, negative_reports = run_simulation(days, well, members)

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
                    "initial_lev": ini_water_level
                }

                save_run_data(f"SingleRun_", days_list, water_levels, remaining_members, params, folder="single_runs")
                plot_simulation_results(days_list, water_levels, remaining_members, well)

            else:
                n_runs = 1000
                all_runs_water = []
                all_runs_members = []

                ##Tracking negative need across the entire ensemble
                all_negative_reports = []
                any_negative_found = False

                print(f"\nRunning {n_runs} simulation runs for ensemble plotting...")

                for run in range(n_runs):
                    print(f"\n===== Simulation Run {run + 1} =====")
                    well = Well(level=ini_water_level, capacity=max_capacity, reg=regeneration)
                    members = create_members(initial_no_agents, coop_ratio=cooperativeRatio, shortfall_multiplier=shortfall_multiplier)

                    _, water_levels, remaining_members, neg_reports = run_simulation(days, well, members)

                    if neg_reports:  # if this run had negative needs
                        any_negative_found = True
                        # Prefix with run number for clarity
                        tagged = [f"Run {run + 1}: {msg}" for msg in neg_reports]
                        all_negative_reports.extend(tagged)

                    all_runs_water.append(water_levels)
                    all_runs_members.append(remaining_members)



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
                    "initial_lev": ini_water_level
                }


                if choice == 2:
                    save_ensemble_data(
                        "MembersEnsemble",
                        all_days=[list(range(days))] * n_runs,
                        all_water=all_runs_water,
                        all_members=all_runs_members,
                        params=params,
                        folder="ensemble_runs"
                    )
                    plot_members_ensemble(all_runs_members, days)
                else:
                    save_ensemble_data(
                        "WaterEnsemble",
                        all_days=[list(range(days))] * n_runs,
                        all_water=all_runs_water,
                        all_members=all_runs_members,
                        params=params,
                        folder="ensemble_runs"
                    )
                    plot_water_ensemble(all_runs_water, days)

        except ValueError as e:
            # Any ValueError from Well creation or simulation
            print("Simulation aborted due to invalid well settings:")
            print(e)
            return

        break  # exit menu after valid run

choose_visualization()