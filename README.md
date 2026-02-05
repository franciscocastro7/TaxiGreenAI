# 🚖 TaxiGreen – Intelligent Fleet Management System  

## 📌 Overview
TaxiGreen is an intelligent system designed to optimize the management of a mixed taxi fleet, containing both electric and combustion vehicles.  
The project models the problem as a search task, integrates a graph-based city representation, and simulates dynamic real-world conditions such as traffic, vehicle autonomy, and incoming transport requests.

Developed for the Artificial Intelligence course, this project focuses on minimizing operational costs, improving response time, and promoting environmental sustainability.

---

## 🧠 Main Features

### 🔍 Search-Based Problem Formulation
- Definition of state, successor functions, goal test and cost.
- Vehicle-specific constraints (autonomy, capacity, refueling/charging).

### 🗺️ Graph-Based City Representation
- Nodes: pickup zones, charging stations, fuel stations.
- Edges: distances, travel times, dynamic traffic variation.

### 🤖 Implemented Search Algorithms
- Breadth-First Search (BFS)  
- Depth-First Search (DFS)  
- Uniform Cost Search (UCS)  
- Greedy Search  
- A* with domain-specific heuristics  

### 🚗 Dynamic Simulation
- Random request generation during simulation.
- Real-time autonomy management for electric vehicles.
- Traffic changes affecting travel times.
- Vehicle availability and environmental preferences.

### 📈 Evaluation Metrics
- Average response time  
- Fleet occupancy rate  
- Total operational cost  
- Estimated CO₂ emissions  
- Unanswered or rejected requests  
- Kilometers traveled without passengers  

---

## 📂 Project Structure

```plaintext
IA-Grupo24-main/
│
├── src/
│   ├── algorithms/            # Search algorithms (uninformed + informed)
│   ├── data/                  # JSON files with city data, vehicles, and requests
│   ├── graph.py               # Graph structure and helpers
│   ├── graph_visual.py        # Graph visualization tool
│   ├── simulation.py          # Dynamic simulation engine
│   ├── strategies.py          # Fleet allocation and decision strategies
│   ├── traffic.py             # Traffic model with dynamic conditions
│   ├── main.py                # Main entry point of the system
│   └── ...
│
├── graph.png                  # Visual representation of the city graph
├── Relatório.pdf              # Project report
└── README.md                  # Documentation
