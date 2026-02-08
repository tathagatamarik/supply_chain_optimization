"""
Data Generation Utilities for Supply Chain Optimization
Generates realistic synthetic data for warehouses, retail points, and demand patterns
"""

import numpy as np
import pandas as pd
from typing import Tuple, Dict, List
from config import *


class DataGenerator:
    """Generate synthetic supply chain data for optimization"""
    
    def __init__(self, seed: int = 42):
        """Initialize data generator with random seed"""
        np.random.seed(seed)
        self.seed = seed
    
    def generate_locations(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Generate warehouse and retail point locations
        
        Returns:
            warehouses: DataFrame with warehouse information
            retail_points: DataFrame with retail point information
        """
        # Generate warehouse locations (more sparse)
        warehouses = pd.DataFrame({
            'warehouse_id': range(NETWORK_CONFIG['num_warehouses']),
            'latitude': np.random.uniform(
                GEOGRAPHY['min_lat'], 
                GEOGRAPHY['max_lat'], 
                NETWORK_CONFIG['num_warehouses']
            ),
            'longitude': np.random.uniform(
                GEOGRAPHY['min_lon'], 
                GEOGRAPHY['max_lon'], 
                NETWORK_CONFIG['num_warehouses']
            ),
            'capacity': np.random.randint(
                COST_PARAMS['warehouse_capacity'] * 0.8,
                COST_PARAMS['warehouse_capacity'] * 1.2,
                NETWORK_CONFIG['num_warehouses']
            ),
            'fixed_cost': np.random.normal(
                COST_PARAMS['fixed_warehouse_cost'],
                COST_PARAMS['fixed_warehouse_cost'] * 0.2,
                NETWORK_CONFIG['num_warehouses']
            ),
            'operational': np.random.choice([True, False], 
                                           NETWORK_CONFIG['num_warehouses'],
                                           p=[0.85, 0.15])
        })
        
        # Generate retail point locations (more dense)
        retail_points = pd.DataFrame({
            'retail_id': range(NETWORK_CONFIG['num_retail_points']),
            'latitude': np.random.uniform(
                GEOGRAPHY['min_lat'], 
                GEOGRAPHY['max_lat'], 
                NETWORK_CONFIG['num_retail_points']
            ),
            'longitude': np.random.uniform(
                GEOGRAPHY['min_lon'], 
                GEOGRAPHY['max_lon'], 
                NETWORK_CONFIG['num_retail_points']
            ),
            'avg_daily_demand': np.random.gamma(
                shape=4, 
                scale=DEMAND_PARAMS['mean_daily_demand']/4,
                size=NETWORK_CONFIG['num_retail_points']
            ),
            'demand_std_dev': lambda x: x * 0.3,  # Will apply below
        })
        
        # Calculate demand standard deviation as function of mean
        retail_points['demand_std_dev'] = retail_points['avg_daily_demand'] * 0.3
        
        return warehouses, retail_points
    
    def calculate_distance_matrix(self, 
                                  warehouses: pd.DataFrame, 
                                  retail_points: pd.DataFrame) -> np.ndarray:
        """
        Calculate Euclidean distance matrix between warehouses and retail points
        
        Args:
            warehouses: DataFrame with warehouse locations
            retail_points: DataFrame with retail point locations
            
        Returns:
            distance_matrix: 2D array of distances (miles)
        """
        # Extract coordinates
        wh_coords = warehouses[['latitude', 'longitude']].values
        retail_coords = retail_points[['latitude', 'longitude']].values
        
        # Calculate distances (simplified - using Euclidean approximation)
        # 1 degree ≈ 69 miles at mid-latitudes
        distances = np.zeros((len(warehouses), len(retail_points)))
        
        for i, wh in enumerate(wh_coords):
            for j, ret in enumerate(retail_coords):
                lat_diff = (wh[0] - ret[0]) * 69
                lon_diff = (wh[1] - ret[1]) * 69 * np.cos(np.radians(wh[0]))
                distances[i, j] = np.sqrt(lat_diff**2 + lon_diff**2)
        
        return distances
    
    def generate_demand_timeseries(self, 
                                   retail_points: pd.DataFrame, 
                                   num_days: int = 365) -> pd.DataFrame:
        """
        Generate time series demand data with seasonality and trend
        
        Args:
            retail_points: DataFrame with retail information
            num_days: Number of days to simulate
            
        Returns:
            demand_data: DataFrame with daily demand for each retail point
        """
        dates = pd.date_range(start='2024-01-01', periods=num_days, freq='D')
        
        # Initialize demand array
        demand_data = np.zeros((num_days, len(retail_points)))
        
        # Generate demand for each retail point
        for i, row in retail_points.iterrows():
            mean_demand = row['avg_daily_demand']
            std_demand = row['demand_std_dev']
            
            # Add seasonal component
            seasonal = DEMAND_PARAMS['seasonal_amplitude'] * np.sin(
                2 * np.pi * np.arange(num_days) / 365
            )
            
            # Add trend
            trend = np.linspace(0, 
                               (DEMAND_PARAMS['trend_factor'] - 1) * mean_demand,
                               num_days)
            
            # Generate daily demand with randomness
            daily_demand = np.maximum(0, np.random.normal(
                mean_demand * (1 + seasonal) + trend,
                std_demand,
                num_days
            ))
            
            demand_data[:, i] = daily_demand
        
        # Create DataFrame
        demand_df = pd.DataFrame(
            demand_data,
            index=dates,
            columns=[f'retail_{i}' for i in retail_points['retail_id']]
        )
        
        return demand_df
    
    def generate_vehicle_data(self) -> pd.DataFrame:
        """
        Generate vehicle fleet data
        
        Returns:
            vehicles: DataFrame with vehicle information
        """
        vehicles = pd.DataFrame({
            'vehicle_id': range(NETWORK_CONFIG['num_vehicles']),
            'capacity': np.random.choice(
                [800, 1000, 1200],  # Different vehicle sizes
                NETWORK_CONFIG['num_vehicles'],
                p=[0.3, 0.5, 0.2]
            ),
            'cost_per_mile': np.random.normal(
                COST_PARAMS['transport_cost_per_mile'],
                COST_PARAMS['transport_cost_per_mile'] * 0.1,
                NETWORK_CONFIG['num_vehicles']
            ),
            'max_hours': np.random.choice(
                [8, 10, 12],  # Different shift lengths
                NETWORK_CONFIG['num_vehicles'],
                p=[0.2, 0.6, 0.2]
            ),
            'available': np.random.choice(
                [True, False],
                NETWORK_CONFIG['num_vehicles'],
                p=[0.95, 0.05]
            )
        })
        
        return vehicles
    
    def generate_product_data(self, num_products: int = 100) -> pd.DataFrame:
        """
        Generate product catalog with ABC classification
        
        Args:
            num_products: Number of products to generate
            
        Returns:
            products: DataFrame with product information
        """
        # Generate base product data
        products = pd.DataFrame({
            'product_id': range(num_products),
            'unit_value': np.random.lognormal(
                mean=np.log(COST_PARAMS['unit_product_value']),
                sigma=0.5,
                size=num_products
            ),
            'annual_volume': np.random.pareto(a=1.5, size=num_products) * 10000
        })
        
        # Calculate cumulative contribution
        products = products.sort_values('annual_volume', ascending=False)
        products['cumulative_pct'] = (
            products['annual_volume'].cumsum() / products['annual_volume'].sum()
        )
        
        # ABC Classification
        products['abc_class'] = 'C'
        products.loc[
            products['cumulative_pct'] <= ABC_PARAMS['class_a_threshold'], 
            'abc_class'
        ] = 'A'
        products.loc[
            (products['cumulative_pct'] > ABC_PARAMS['class_a_threshold']) & 
            (products['cumulative_pct'] <= ABC_PARAMS['class_b_threshold']), 
            'abc_class'
        ] = 'B'
        
        # Assign service levels based on ABC class
        service_levels = {
            'A': ABC_PARAMS['class_a_service_level'],
            'B': ABC_PARAMS['class_b_service_level'],
            'C': ABC_PARAMS['class_c_service_level']
        }
        products['target_service_level'] = products['abc_class'].map(service_levels)
        
        # Calculate holding cost
        products['holding_cost'] = (
            products['unit_value'] * COST_PARAMS['holding_cost_rate']
        )
        
        return products.reset_index(drop=True)
    
    def generate_complete_dataset(self) -> Dict:
        """
        Generate complete dataset for supply chain optimization
        
        Returns:
            data: Dictionary containing all generated datasets
        """
        print("Generating supply chain data...")
        
        # Generate location data
        warehouses, retail_points = self.generate_locations()
        print(f" Generated {len(warehouses)} warehouses and {len(retail_points)} retail points")
        
        # Calculate distances
        distance_matrix = self.calculate_distance_matrix(warehouses, retail_points)
        print(f" Calculated distance matrix ({distance_matrix.shape})")
        
        # Generate demand data
        demand_data = self.generate_demand_timeseries(retail_points)
        print(f" Generated demand time series ({demand_data.shape})")
        
        # Generate vehicle data
        vehicles = self.generate_vehicle_data()
        print(f" Generated {len(vehicles)} vehicles")
        
        # Generate product data
        products = self.generate_product_data()
        print(f" Generated {len(products)} products")
        
        return {
            'warehouses': warehouses,
            'retail_points': retail_points,
            'distance_matrix': distance_matrix,
            'demand_data': demand_data,
            'vehicles': vehicles,
            'products': products
        }


def calculate_baseline_costs(data: Dict) -> Dict[str, float]:
    """
    Calculate baseline costs before optimization
    
    Args:
        data: Dictionary containing supply chain data
        
    Returns:
        costs: Dictionary of baseline costs
    """
    # Transportation cost (simplified calculation)
    avg_distance = data['distance_matrix'].mean()
    total_demand = data['demand_data'].sum().sum()
    
    transport_cost = (
        total_demand * COST_PARAMS['transport_cost_per_unit'] +
        total_demand * avg_distance * COST_PARAMS['transport_cost_per_mile'] / 
        COST_PARAMS['vehicle_capacity']
    )
    
    # Warehouse costs
    num_operational = data['warehouses']['operational'].sum()
    warehouse_cost = (
        num_operational * COST_PARAMS['fixed_warehouse_cost'] * 12
    )
    
    # Inventory carrying costs (simplified)
    avg_inventory = total_demand / 365 * INVENTORY_PARAMS['lead_time_days']
    inventory_cost = (
        avg_inventory * COST_PARAMS['unit_product_value'] * 
        COST_PARAMS['holding_cost_rate']
    )
    
    # Vehicle costs
    vehicle_cost = (
        len(data['vehicles']) * COST_PARAMS['vehicle_fixed_cost'] * 365
    )
    
    total_cost = transport_cost + warehouse_cost + inventory_cost + vehicle_cost
    
    return {
        'transport_cost': transport_cost,
        'warehouse_cost': warehouse_cost,
        'inventory_cost': inventory_cost,
        'vehicle_cost': vehicle_cost,
        'total_cost': total_cost,
        'transport_pct_revenue': (transport_cost / NETWORK_CONFIG['annual_volume']) * 100
    }


if __name__ == "__main__":
    # Test data generation
    generator = DataGenerator(seed=42)
    data = generator.generate_complete_dataset()
    baseline_costs = calculate_baseline_costs(data)
    
    print("\n" + "="*50)
    print("BASELINE COSTS")
    print("="*50)
    for key, value in baseline_costs.items():
        if 'pct' in key:
            print(f"{key}: {value:.2f}%")
        else:
            print(f"{key}: ${value:,.0f}")
