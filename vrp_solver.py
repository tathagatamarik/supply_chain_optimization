"""
Vehicle Routing Problem (VRP) Solver
Implements Capacitated VRP with Time Windows (CVRPTW)
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple
from dataclasses import dataclass
import random
from config import *


@dataclass
class Route:
    """Represents a vehicle route"""
    vehicle_id: int
    stops: List[int]  # List of retail point indices
    load: float
    distance: float
    duration: float  # hours
    cost: float


class VRPSolver:
    """Vehicle Routing Problem solver with multiple algorithms"""
    
    def __init__(self, data: Dict, warehouse_id: int = 0):
        """
        Initialize VRP solver
        
        Args:
            data: Dictionary containing retail_points, vehicles, distance_matrix
            warehouse_id: Index of warehouse (depot) for routing
        """
        self.data = data
        self.warehouse_id = warehouse_id
        self.retail_points = data['retail_points']
        self.vehicles = data['vehicles']
        self.warehouses = data['warehouses']
        
        # Get distances from warehouse to retail points
        self.distances = data['distance_matrix'][warehouse_id, :]
        
        # Calculate distance matrix between retail points
        self.retail_distances = self._calculate_retail_distances()
        
        self.routes = None
    
    def _calculate_retail_distances(self) -> np.ndarray:
        """Calculate distance matrix between retail points"""
        n = len(self.retail_points)
        distances = np.zeros((n, n))
        
        coords = self.retail_points[['latitude', 'longitude']].values
        
        for i in range(n):
            for j in range(n):
                if i != j:
                    lat_diff = (coords[i, 0] - coords[j, 0]) * 69
                    lon_diff = (coords[i, 1] - coords[j, 1]) * 69 * np.cos(
                        np.radians(coords[i, 0])
                    )
                    distances[i, j] = np.sqrt(lat_diff**2 + lon_diff**2)
        
        return distances
    
    def clarke_wright_savings(self, demands: np.ndarray) -> List[Route]:
        """
        Clarke-Wright Savings Algorithm for initial solution
        
        Args:
            demands: Array of demand at each retail point
            
        Returns:
            routes: List of Route objects
        """
        print("Running Clarke-Wright Savings algorithm...")
        
        n = len(demands)
        
        # Calculate savings for all pairs
        savings = []
        for i in range(n):
            for j in range(i + 1, n):
                if i != j:
                    # Savings from combining routes i and j
                    s = (self.distances[i] + self.distances[j] - 
                         self.retail_distances[i, j])
                    savings.append((s, i, j))
        
        # Sort by savings (descending)
        savings.sort(reverse=True, key=lambda x: x[0])
        
        # Initialize routes (one per customer)
        routes = {i: [i] for i in range(n)}
        route_loads = {i: demands[i] for i in range(n)}
        
        # Get available vehicles and their capacities
        available_vehicles = self.vehicles[self.vehicles['available']].copy()
        vehicle_capacity = available_vehicles['capacity'].mean()
        
        # Merge routes based on savings
        for saving, i, j in savings:
            # Find routes containing i and j
            route_i = None
            route_j = None
            
            for r_id, route in routes.items():
                if i in route:
                    route_i = r_id
                if j in route:
                    route_j = r_id
            
            # Check if routes can be merged
            if (route_i is not None and route_j is not None and 
                route_i != route_j):
                
                combined_load = route_loads[route_i] + route_loads[route_j]
                
                # Check capacity constraint
                if combined_load <= vehicle_capacity:
                    # Merge routes
                    # Check if i and j are at ends of their routes
                    route_i_list = routes[route_i]
                    route_j_list = routes[route_j]
                    
                    if (i == route_i_list[-1] and j == route_j_list[0]):
                        # Merge: route_i + route_j
                        routes[route_i] = route_i_list + route_j_list
                        route_loads[route_i] = combined_load
                        del routes[route_j]
                        del route_loads[route_j]
                    elif (j == route_j_list[-1] and i == route_i_list[0]):
                        # Merge: route_j + route_i
                        routes[route_j] = route_j_list + route_i_list
                        route_loads[route_j] = combined_load
                        del routes[route_i]
                        del route_loads[route_i]
        
        # Convert to Route objects
        route_objects = []
        for vehicle_id, (route_id, stops) in enumerate(routes.items()):
            distance, duration = self._calculate_route_metrics(stops)
            cost = self._calculate_route_cost(distance, duration, route_loads[route_id])
            
            route_objects.append(Route(
                vehicle_id=vehicle_id,
                stops=stops,
                load=route_loads[route_id],
                distance=distance,
                duration=duration,
                cost=cost
            ))
        
        print(f"✓ Generated {len(route_objects)} routes")
        return route_objects
    
    def _calculate_route_metrics(self, stops: List[int]) -> Tuple[float, float]:
        """
        Calculate distance and duration for a route
        
        Args:
            stops: List of retail point indices
            
        Returns:
            distance: Total distance in miles
            duration: Total duration in hours
        """
        if not stops:
            return 0.0, 0.0
        
        # Distance from warehouse to first stop
        distance = self.distances[stops[0]]
        
        # Distance between stops
        for i in range(len(stops) - 1):
            distance += self.retail_distances[stops[i], stops[i+1]]
        
        # Return to warehouse
        distance += self.distances[stops[-1]]
        
        # Calculate duration
        travel_time = distance / VRP_PARAMS['avg_speed_mph']
        service_time = len(stops) * VRP_PARAMS['service_time_minutes'] / 60
        break_time = VRP_PARAMS['break_duration_minutes'] / 60 if travel_time > 4 else 0
        
        duration = travel_time + service_time + break_time
        
        return distance, duration
    
    def _calculate_route_cost(self, 
                             distance: float, 
                             duration: float, 
                             load: float) -> float:
        """
        Calculate cost of a route
        
        Args:
            distance: Route distance
            duration: Route duration
            load: Route load
            
        Returns:
            cost: Total route cost
        """
        distance_cost = distance * COST_PARAMS['transport_cost_per_mile']
        time_cost = duration * COST_PARAMS['driver_cost_per_hour']
        vehicle_cost = COST_PARAMS['vehicle_fixed_cost']
        
        return distance_cost + time_cost + vehicle_cost
    
    def local_search_improvement(self, 
                                routes: List[Route], 
                                max_iterations: int = 100) -> List[Route]:
        """
        Improve routes using local search (2-opt and relocate)
        
        Args:
            routes: Initial routes
            max_iterations: Maximum iterations
            
        Returns:
            improved_routes: Improved routes
        """
        print("Improving routes with local search...")
        
        improved = True
        iteration = 0
        current_routes = routes.copy()
        
        while improved and iteration < max_iterations:
            improved = False
            iteration += 1
            
            # Try 2-opt within each route
            for i, route in enumerate(current_routes):
                if len(route.stops) > 3:
                    new_stops = self._two_opt(route.stops)
                    
                    # Check if improvement
                    new_distance, new_duration = self._calculate_route_metrics(new_stops)
                    new_cost = self._calculate_route_cost(
                        new_distance, new_duration, route.load
                    )
                    
                    if new_cost < route.cost:
                        current_routes[i] = Route(
                            vehicle_id=route.vehicle_id,
                            stops=new_stops,
                            load=route.load,
                            distance=new_distance,
                            duration=new_duration,
                            cost=new_cost
                        )
                        improved = True
            
            # Try relocate between routes
            if not improved and len(current_routes) > 1:
                for i in range(len(current_routes)):
                    for j in range(len(current_routes)):
                        if i != j and len(current_routes[i].stops) > 1:
                            # Try moving a customer from route i to route j
                            new_routes = self._try_relocate(
                                current_routes, i, j
                            )
                            if new_routes is not None:
                                current_routes = new_routes
                                improved = True
                                break
                    if improved:
                        break
        
        print(f"✓ Local search completed in {iteration} iterations")
        return current_routes
    
    def _two_opt(self, stops: List[int]) -> List[int]:
        """
        Apply 2-opt improvement to a route
        
        Args:
            stops: Current stop sequence
            
        Returns:
            improved_stops: Improved stop sequence
        """
        best_stops = stops.copy()
        best_distance = self._calculate_route_metrics(stops)[0]
        
        for i in range(1, len(stops) - 1):
            for j in range(i + 1, len(stops)):
                # Reverse segment between i and j
                new_stops = stops[:i] + stops[i:j+1][::-1] + stops[j+1:]
                new_distance = self._calculate_route_metrics(new_stops)[0]
                
                if new_distance < best_distance:
                    best_stops = new_stops
                    best_distance = new_distance
        
        return best_stops
    
    def _try_relocate(self, 
                     routes: List[Route], 
                     from_idx: int, 
                     to_idx: int) -> List[Route]:
        """
        Try to relocate a customer from one route to another
        
        Args:
            routes: Current routes
            from_idx: Index of route to take customer from
            to_idx: Index of route to add customer to
            
        Returns:
            new_routes: New route configuration if improvement found, else None
        """
        from_route = routes[from_idx]
        to_route = routes[to_idx]
        
        vehicle_capacity = self.vehicles['capacity'].mean()
        
        # Try each customer in from_route
        for cust_idx, customer in enumerate(from_route.stops):
            customer_demand = self.retail_points.iloc[customer]['avg_daily_demand']
            
            # Check if to_route has capacity
            if to_route.load + customer_demand <= vehicle_capacity:
                # Create new routes
                new_from_stops = [s for i, s in enumerate(from_route.stops) if i != cust_idx]
                new_to_stops = to_route.stops + [customer]
                
                # Calculate costs
                from_dist, from_dur = self._calculate_route_metrics(new_from_stops)
                to_dist, to_dur = self._calculate_route_metrics(new_to_stops)
                
                new_from_cost = self._calculate_route_cost(
                    from_dist, from_dur, 
                    from_route.load - customer_demand
                )
                new_to_cost = self._calculate_route_cost(
                    to_dist, to_dur,
                    to_route.load + customer_demand
                )
                
                old_cost = from_route.cost + to_route.cost
                new_cost = new_from_cost + new_to_cost
                
                # Check if improvement
                if new_cost < old_cost:
                    new_routes = routes.copy()
                    new_routes[from_idx] = Route(
                        vehicle_id=from_route.vehicle_id,
                        stops=new_from_stops,
                        load=from_route.load - customer_demand,
                        distance=from_dist,
                        duration=from_dur,
                        cost=new_from_cost
                    )
                    new_routes[to_idx] = Route(
                        vehicle_id=to_route.vehicle_id,
                        stops=new_to_stops,
                        load=to_route.load + customer_demand,
                        distance=to_dist,
                        duration=to_dur,
                        cost=new_to_cost
                    )
                    return new_routes
        
        return None
    
    def solve(self, sample_size: int = None) -> List[Route]:
        """
        Solve VRP for the given warehouse
        
        Args:
            sample_size: Number of retail points to include (None = all)
            
        Returns:
            routes: List of optimized routes
        """
        print(f"\n{'='*60}")
        print(f"SOLVING VRP FOR WAREHOUSE {self.warehouse_id}")
        print(f"{'='*60}\n")
        
        # Sample retail points if specified
        if sample_size and sample_size < len(self.retail_points):
            indices = random.sample(range(len(self.retail_points)), sample_size)
            demands = self.retail_points.iloc[indices]['avg_daily_demand'].values
        else:
            indices = list(range(len(self.retail_points)))
            demands = self.retail_points['avg_daily_demand'].values
        
        # Generate initial solution
        initial_routes = self.clarke_wright_savings(demands)
        
        # Improve solution
        improved_routes = self.local_search_improvement(initial_routes)
        
        # Store results
        self.routes = improved_routes
        
        # Print summary
        total_cost = sum(r.cost for r in improved_routes)
        total_distance = sum(r.distance for r in improved_routes)
        total_load = sum(r.load for r in improved_routes)
        avg_utilization = (total_load / 
                          (len(improved_routes) * self.vehicles['capacity'].mean())) * 100
        
        print(f"\n{'='*60}")
        print("ROUTING SUMMARY")
        print(f"{'='*60}")
        print(f"Number of routes: {len(improved_routes)}")
        print(f"Total distance: {total_distance:,.0f} miles")
        print(f"Total cost: ${total_cost:,.0f}")
        print(f"Average utilization: {avg_utilization:.1f}%")
        print(f"Customers served: {sum(len(r.stops) for r in improved_routes)}")
        
        return improved_routes
    
    def get_route_dataframe(self) -> pd.DataFrame:
        """
        Convert routes to DataFrame format
        
        Returns:
            routes_df: DataFrame with route information
        """
        if self.routes is None:
            raise ValueError("No routes available. Run solve() first.")
        
        route_data = []
        for route in self.routes:
            route_data.append({
                'vehicle_id': route.vehicle_id,
                'num_stops': len(route.stops),
                'load': route.load,
                'distance': route.distance,
                'duration': route.duration,
                'cost': route.cost,
                'utilization_pct': (route.load / self.vehicles['capacity'].mean()) * 100,
                'stops': ','.join(map(str, route.stops))
            })
        
        return pd.DataFrame(route_data)
    
    def calculate_vrp_metrics(self) -> Dict[str, float]:
        """
        Calculate VRP performance metrics
        
        Returns:
            metrics: Dictionary of VRP metrics
        """
        if self.routes is None:
            raise ValueError("No routes available. Run solve() first.")
        
        total_distance = sum(r.distance for r in self.routes)
        total_cost = sum(r.cost for r in self.routes)
        total_load = sum(r.load for r in self.routes)
        vehicle_capacity = self.vehicles['capacity'].mean()
        
        metrics = {
            'num_routes': len(self.routes),
            'total_distance': total_distance,
            'avg_distance_per_route': total_distance / len(self.routes),
            'total_cost': total_cost,
            'cost_per_mile': total_cost / total_distance if total_distance > 0 else 0,
            'total_load': total_load,
            'avg_utilization_pct': (total_load / (len(self.routes) * vehicle_capacity)) * 100,
            'customers_served': sum(len(r.stops) for r in self.routes),
            'avg_customers_per_route': sum(len(r.stops) for r in self.routes) / len(self.routes)
        }
        
        return metrics


if __name__ == "__main__":
    # Test VRP solver
    from data_generator import DataGenerator
    
    generator = DataGenerator(seed=42)
    data = generator.generate_complete_dataset()
    
    print("\n" + "="*60)
    print("VEHICLE ROUTING PROBLEM SOLVER")
    print("="*60)
    
    # Solve for first warehouse with sample of retail points
    solver = VRPSolver(data, warehouse_id=0)
    routes = solver.solve(sample_size=100)  # Use subset for testing
    
    # Get metrics
    print("\n" + "="*60)
    print("VRP METRICS")
    print("="*60)
    metrics = solver.calculate_vrp_metrics()
    for key, value in metrics.items():
        if 'pct' in key:
            print(f"{key}: {value:.2f}%")
        elif 'cost' in key or 'distance' in key:
            print(f"{key}: {value:,.2f}")
        else:
            print(f"{key}: {value:,.0f}")
    
    # Show route details
    print("\n" + "="*60)
    print("ROUTE DETAILS (First 5)")
    print("="*60)
    routes_df = solver.get_route_dataframe()
    print(routes_df.head())
