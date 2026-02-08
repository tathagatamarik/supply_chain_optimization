"""
Mixed Integer Linear Programming (MILP) for Network Design Optimization
Determines optimal warehouse locations and flow allocations
"""

import numpy as np
import pandas as pd
from pulp import *
from typing import Dict, Tuple
from config import *


class NetworkDesignOptimizer:
    """MILP-based network design optimization"""
    
    def __init__(self, data: Dict):
        """
        Initialize optimizer with supply chain data
        
        Args:
            data: Dictionary containing warehouses, retail_points, distance_matrix
        """
        self.data = data
        self.warehouses = data['warehouses']
        self.retail_points = data['retail_points']
        self.distances = data['distance_matrix']
        self.model = None
        self.results = None
    
    def build_model(self) -> LpProblem:
        """
        Build MILP model for network design optimization
        
        Returns:
            model: PuLP optimization model
        """
        print("Building MILP network design model...")
        
        # Create the model
        model = LpProblem("Network_Design_Optimization", LpMinimize)
        
        # Sets
        I = range(len(self.warehouses))  # Warehouses
        J = range(len(self.retail_points))  # Retail points
        
        # Decision Variables
        # Binary: whether to open warehouse i
        y = {i: LpVariable(f"y_{i}", cat='Binary') 
             for i in I}
        
        # Continuous: flow from warehouse i to retail point j
        x = {(i, j): LpVariable(f"x_{i}_{j}", lowBound=0) 
             for i in I for j in J}
        
        # Store variables for later access
        self.y = y
        self.x = x
        
        # Objective Function: Minimize total costs
        # Fixed costs + Transportation costs + Distance-based costs
        fixed_cost = lpSum([
            self.warehouses.iloc[i]['fixed_cost'] * 12 * y[i] 
            for i in I
        ])
        
        transport_cost = lpSum([
            x[i, j] * COST_PARAMS['transport_cost_per_unit']
            for i in I for j in J
        ])
        
        distance_cost = lpSum([
            x[i, j] * self.distances[i, j] * 
            COST_PARAMS['transport_cost_per_mile'] / COST_PARAMS['vehicle_capacity']
            for i in I for j in J
        ])
        
        model += fixed_cost + transport_cost + distance_cost, "Total_Cost"
        
        # Constraints
        # 1. Demand satisfaction: each retail point must receive its demand
        annual_demand = self.retail_points['avg_daily_demand'].values * 365
        
        for j in J:
            model += (
                lpSum([x[i, j] for i in I]) >= annual_demand[j],
                f"Demand_Satisfaction_{j}"
            )
        
        # 2. Capacity constraints: cannot exceed warehouse capacity
        for i in I:
            model += (
                lpSum([x[i, j] for j in J]) <= 
                self.warehouses.iloc[i]['capacity'] * 365 * y[i],
                f"Capacity_Limit_{i}"
            )
        
        # 3. Service level constraints: maximum distance
        for i in I:
            for j in J:
                model += (
                    x[i, j] <= annual_demand[j] * y[i],
                    f"Service_Distance_{i}_{j}"
                )
                
                # Only allow assignment if within service distance
                if self.distances[i, j] > SERVICE_PARAMS['max_distance_miles']:
                    model += (x[i, j] == 0, f"Max_Distance_{i}_{j}")
        
        # 4. Minimum number of open warehouses (ensure redundancy)
        model += (
            lpSum([y[i] for i in I]) >= int(0.3 * len(I)),
            "Min_Warehouses"
        )
        
        # 5. Flow conservation: no flow if warehouse is closed
        for i in I:
            for j in J:
                model += (
                    x[i, j] <= annual_demand[j] * y[i],
                    f"Flow_Conservation_{i}_{j}"
                )
        
        self.model = model
        return model
    
    def solve(self, time_limit: int = None) -> Dict:
        """
        Solve the optimization model
        
        Args:
            time_limit: Maximum solve time in seconds
            
        Returns:
            results: Dictionary containing optimization results
        """
        if self.model is None:
            self.build_model()
        
        print("Solving MILP model...")
        
        # Set solver parameters
        solver = PULP_CBC_CMD(
            timeLimit=time_limit or SOLVER_PARAMS['time_limit_seconds'],
            gapRel=SOLVER_PARAMS['mip_gap'],
            threads=SOLVER_PARAMS['threads'],
            msg=1
        )
        
        # Solve
        status = self.model.solve(solver)
        
        # Extract results
        if status == 1:  # Optimal solution found
            print(f"✓ Optimal solution found!")
            
            # Extract warehouse decisions
            open_warehouses = [
                i for i in range(len(self.warehouses))
                if self.y[i].varValue > 0.5
            ]
            
            # Extract flow assignments
            flows = {}
            for i in range(len(self.warehouses)):
                for j in range(len(self.retail_points)):
                    flow = self.x[i, j].varValue
                    if flow is not None and flow > 0.001:
                        flows[(i, j)] = flow
            
            # Calculate metrics
            total_cost = value(self.model.objective)
            num_open = len(open_warehouses)
            utilization = self._calculate_utilization(flows)
            
            self.results = {
                'status': 'Optimal',
                'objective_value': total_cost,
                'open_warehouses': open_warehouses,
                'num_open_warehouses': num_open,
                'flows': flows,
                'warehouse_utilization': utilization,
                'total_flow': sum(flows.values()),
            }
            
            print(f"  Total Cost: ${total_cost:,.0f}")
            print(f"  Warehouses Open: {num_open} / {len(self.warehouses)}")
            print(f"  Average Utilization: {np.mean(list(utilization.values())):.1f}%")
            
        else:
            print(f"✗ Optimization failed with status: {LpStatus[status]}")
            self.results = {
                'status': LpStatus[status],
                'objective_value': None
            }
        
        return self.results
    
    def _calculate_utilization(self, flows: Dict) -> Dict[int, float]:
        """Calculate utilization rate for each open warehouse"""
        utilization = {}
        
        for i in range(len(self.warehouses)):
            total_flow = sum(
                flow for (wh, ret), flow in flows.items() 
                if wh == i
            )
            capacity = self.warehouses.iloc[i]['capacity'] * 365
            
            if capacity > 0:
                utilization[i] = (total_flow / capacity) * 100
            else:
                utilization[i] = 0
        
        return utilization
    
    def get_assignment_matrix(self) -> pd.DataFrame:
        """
        Get warehouse-retail assignment matrix
        
        Returns:
            assignment_df: DataFrame showing assignments
        """
        if self.results is None:
            raise ValueError("Model not solved yet. Call solve() first.")
        
        flows = self.results['flows']
        
        # Create assignment matrix
        assignments = []
        for (i, j), flow in flows.items():
            if flow > 0.001:
                assignments.append({
                    'warehouse_id': i,
                    'retail_id': j,
                    'flow': flow,
                    'distance': self.distances[i, j],
                    'transport_cost': flow * COST_PARAMS['transport_cost_per_unit']
                })
        
        return pd.DataFrame(assignments)
    
    def generate_summary_report(self) -> pd.DataFrame:
        """
        Generate summary report of optimization results
        
        Returns:
            summary: DataFrame with warehouse-level summary
        """
        if self.results is None:
            raise ValueError("Model not solved yet. Call solve() first.")
        
        summary_data = []
        
        for i in self.results['open_warehouses']:
            # Get flows from this warehouse
            warehouse_flows = {
                (wh, ret): flow 
                for (wh, ret), flow in self.results['flows'].items()
                if wh == i
            }
            
            total_flow = sum(warehouse_flows.values())
            num_retail_served = len(warehouse_flows)
            capacity = self.warehouses.iloc[i]['capacity'] * 365
            
            summary_data.append({
                'warehouse_id': i,
                'latitude': self.warehouses.iloc[i]['latitude'],
                'longitude': self.warehouses.iloc[i]['longitude'],
                'capacity': capacity,
                'total_flow': total_flow,
                'utilization_pct': (total_flow / capacity) * 100,
                'retail_points_served': num_retail_served,
                'fixed_cost': self.warehouses.iloc[i]['fixed_cost'] * 12
            })
        
        return pd.DataFrame(summary_data)
    
    def calculate_cost_breakdown(self) -> Dict[str, float]:
        """
        Calculate detailed cost breakdown
        
        Returns:
            costs: Dictionary of cost components
        """
        if self.results is None:
            raise ValueError("Model not solved yet. Call solve() first.")
        
        # Fixed costs
        fixed_cost = sum(
            self.warehouses.iloc[i]['fixed_cost'] * 12
            for i in self.results['open_warehouses']
        )
        
        # Variable costs
        transport_cost = sum(
            flow * COST_PARAMS['transport_cost_per_unit']
            for flow in self.results['flows'].values()
        )
        
        # Distance-based costs
        distance_cost = sum(
            flow * self.distances[i, j] * 
            COST_PARAMS['transport_cost_per_mile'] / COST_PARAMS['vehicle_capacity']
            for (i, j), flow in self.results['flows'].items()
        )
        
        total_cost = fixed_cost + transport_cost + distance_cost
        
        return {
            'fixed_cost': fixed_cost,
            'transport_cost': transport_cost,
            'distance_cost': distance_cost,
            'total_cost': total_cost,
            'transport_pct_revenue': (
                (transport_cost + distance_cost) / NETWORK_CONFIG['annual_volume']
            ) * 100
        }


if __name__ == "__main__":
    # Test the optimizer
    from data_generator import DataGenerator
    
    generator = DataGenerator(seed=42)
    data = generator.generate_complete_dataset()
    
    print("\n" + "="*60)
    print("NETWORK DESIGN OPTIMIZATION - MILP")
    print("="*60 + "\n")
    
    optimizer = NetworkDesignOptimizer(data)
    results = optimizer.solve(time_limit=120)
    
    if results['status'] == 'Optimal':
        print("\n" + "="*60)
        print("COST BREAKDOWN")
        print("="*60)
        costs = optimizer.calculate_cost_breakdown()
        for key, value in costs.items():
            if 'pct' in key:
                print(f"{key}: {value:.2f}%")
            else:
                print(f"{key}: ${value:,.0f}")
        
        print("\n" + "="*60)
        print("WAREHOUSE SUMMARY")
        print("="*60)
        summary = optimizer.generate_summary_report()
        print(summary.head(10))
