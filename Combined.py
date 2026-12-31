import streamlit as st
import matplotlib.pyplot as plt
from uxsim import *

# US customary to metric
def ft(value):
    return value * 0.3048

def miles(value):
    return value * 1609.344

def mph(value):
    return value * 0.44704

def veh_per_mile(value):
    return value / 1609.344

def vph(value):
    return value / 3600


# Metric to US customary
def to_ft(value):
    return value / 0.3048

def to_miles(value):
    return value / 1609.344

def to_mph(value):
    return value / 0.44704

def to_vph(value):
    return value * 3600

st.set_page_config(layout="wide")
st.title("Two-to-one merge")
left, right = st.columns([1, 1], gap="large")

# 1. Inputs and variables

t_max = 3600
t_start = 0
t_end = 3600

with left:
    d1 = st.slider("Demand 1 (veh/hr)", 0, 2000, 1000, 100)
    d2 = st.slider("Demand 2 (veh/hr)", 0, 2000, 1000, 100)
    p1 = st.slider("Priority 1", 1, 5, 1, 1)
    p2 = st.slider("Priority 2", 1, 5, 1, 1)
    u = st.slider("Free-flow speed (mph)", 55, 75, 70, 5)
    k = st.slider("Jam density (veh/mil)", 5, 200, 190, 5)
    tau = st.slider("Reaction time (s)", 1.5, 3.00, 2.50, 0.25)

# 2. Capacity and Throughput

C = 3600 * mph(u) * veh_per_mile(k) / (1 + tau * mph(u) * veh_per_mile(k)) # Capacity
D = d1 + d2 # Total demand
q = min(D, C) # Throughput

# 3. Split between approaches
q1, q2 = d1, d2
warning_message = "### :green[At or under capacity: throughput equals demand.]"

if D > C:
    warning_message = "### :red[Over Capacity: A queue is forming.]"
    share1 = C * p1 / (p1 + p2)
    if d1 <= share1:
        q2 = C - d1
    elif d2 <= C - share1:
        q1 = C - d2
    else:
        q1, q2 = share1, C - share1

# 4. Simulation
W = World(
    name = " Merge Bottleneck Simulation",
    deltan = 1, # Defines how many vehicles are grouped together (i.e., platoon size).
                # Basically how many real vehicles are represented by one simulated vehicle (or platoon)
    tmax = t_max, # total simulation time in seconds
    print_mode = 1, # Will print if set to 1
    save_mode = 1, # Whether to save vizualization results
    show_mode = 1, # Whether vizualizations are displayed
    random_seed = 0, # Set random seed. Set to a different value for repeatable results
    reaction_time = tau # Reaction time
)

W.addNode("A", 0, 2)
W.addNode("B", 0, 0) 
W.addNode("Merge_Point", 1, 1)
W.addNode("Destination", 2, 1)

W.addLink("Lane_A", "A", "Merge_Point", length=ft(1000), free_flow_speed=mph(u), jam_density=veh_per_mile(k), merge_priority=p1) 
W.addLink("Lane_B", "B", "Merge_Point", length=ft(1000), free_flow_speed=mph(u), jam_density=veh_per_mile(k), merge_priority=p2) 
W.addLink("Combined_Lane", "Merge_Point", "Destination", length=ft(1000), free_flow_speed=mph(u), jam_density=veh_per_mile(k)) 


W.adddemand("A", "Destination", t_start, t_end, d1/3600)
W.adddemand("B", "Destination", t_start, t_end, d2/3600)

W.exec_simulation()

W.analyzer.link_analysis_coarse()

df = W.analyzer.link_to_pandas()

# Calculate average delay for each link
df["average_delay"] = df["average_travel_time"] - df["free_travel_time"]

# Assign delay to individual variables
delay_A = df["average_delay"].iloc[0]
delay_B = df["average_delay"].iloc[1]
delay_C = df["average_delay"].iloc[2]

# Print results
print(f"Lane A Delay: {delay_A:.2f} seconds")
print(f"Lane B Delay: {delay_B:.2f} seconds")
print(f"Lane C Delay: {max(0, delay_C):.2f} seconds")


# 4. Results

# round to nearest 0.5
def round_to_half(number):
    return round(number * 4) / 4

def sec_to_min(number):
    seconds = round(number)
    minutes = int(number//60)
    remaining_seconds = int(seconds%60)
    time = [minutes, remaining_seconds]
    return time

with left:
    left_two, right_two = st.columns([1, 1], gap="large")
    with left_two:
        with st.container(border=True):
            st.metric("Throughput", f"{q:.0f}"" veh/h")
            st.metric("Capacity", f"{C:.0f}"" veh/h")
    with right_two:
        with st.container(border=True):
            st.metric("Average Delay in Lane A:", f"{max(0, sec_to_min(delay_A)[0])}"" min, " f"{max(0, sec_to_min(delay_A)[1])}"" sec")
            st.metric("Average Delay in Lane B:", f"{max(0, sec_to_min(delay_B)[0])}"" min, " f"{max(0, sec_to_min(delay_B)[1])}"" sec")

            # st.metric("Average Delay in Lane A:", f"{max(0, delay_A):.0f}"" s (" f"{max(0, round_to_half(delay_A/60)):.2f}"" min)")
            # st.metric("Average Delay in Lane B:", f"{max(0, delay_B):.0f}"" s (" f"{max(0, round_to_half(delay_B/60)):.2f}"" min)")

with right:
    with st.container(border=True):
        st.metric("Average Delay in Combined Lane:", f"{max(0, sec_to_min(delay_C)[0])}"" min, " f"{max(0, sec_to_min(delay_C)[1])}"" sec")
    st.write(warning_message)
    st.write("The black dot represents the Throughput")

    # Plateau chart
    fig, ax = plt.subplots()
    plt.grid(True)
    ax.plot([0, C, 4000], [0, C, C])
    ax.plot(D, q, "k.")
    ax.set_ylim(0, 3000)
    ax.set_xlabel("Total demand (veh/hr)")
    ax.set_ylabel("Throughput (veh/hr)")
    st.pyplot(fig)
