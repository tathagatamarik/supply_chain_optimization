"""
Configuration file for Supply Chain Optimization
Contains all parameters and settings for the optimization models
"""

# Network Configuration
NETWORK_CONFIG = {
    'num_warehouses': 250,
    'num_retail_points': 5000,
    'num_vehicles': 800,
    'annual_volume': 2_000_000_000,  # $2B in USD
}

# Cost Parameters
COST_PARAMS = {
    'fixed_warehouse_cost': 50000,  # Monthly fixed cost per warehouse
    'warehouse_capacity': 10000,  # Units
    'vehicle_capacity': 1000,  # Units
    'transport_cost_per_mile': 2.5,  # USD per mile
    'transport_cost_per_unit': 0.5,  # USD per unit
    'holding_cost_rate': 0.25,  # Annual holding cost as fraction of product value
    'stockout_penalty': 100,  # USD per unit stockout
    'unit_product_value': 50,  # USD per unit
    'driver_cost_per_hour': 35,  # USD per hour
    'vehicle_fixed_cost': 500,  # USD per vehicle per day
}

# Service Level Requirements
SERVICE_PARAMS = {
    'max_distance_miles': 150,  # Maximum distance from warehouse to retail
    'target_service_level': 0.95,  # 95% service level
    'max_delivery_time_hours': 24,  # Maximum delivery time
    'time_window_tolerance': 2,  # Hours tolerance for delivery windows
}

# Demand Parameters
DEMAND_PARAMS = {
    'mean_daily_demand': 100,  # Average units per retail point per day
    'demand_std_dev': 30,  # Standard deviation of demand
    'seasonal_amplitude': 0.3,  # Amplitude of seasonal variation
    'trend_factor': 1.02,  # Annual trend multiplier
}

# Vehicle Routing Parameters
VRP_PARAMS = {
    'avg_speed_mph': 45,  # Average vehicle speed
    'service_time_minutes': 30,  # Time spent at each delivery location
    'max_route_duration_hours': 10,  # Maximum driver shift
    'break_duration_minutes': 30,  # Required break time
}

# Simulation Parameters
SIMULATION_PARAMS = {
    'num_simulations': 10000,
    'simulation_days': 365,
    'confidence_level': 0.95,
}

# Optimization Solver Parameters
SOLVER_PARAMS = {
    'time_limit_seconds': 300,  # Maximum time for optimization
    'mip_gap': 0.01,  # 1% optimality gap tolerance
    'threads': 4,  # Number of threads for parallel processing
}

# Geography Parameters (for realistic coordinates)
GEOGRAPHY = {
    'min_lat': 25.0,
    'max_lat': 49.0,
    'min_lon': -125.0,
    'max_lon': -65.0,
}

# Inventory Parameters
INVENTORY_PARAMS = {
    'review_period_days': 7,  # Days between inventory reviews
    'lead_time_days': 3,  # Lead time for replenishment
    'safety_stock_factor': 1.65,  # Z-score for 95% service level
    'reorder_point_method': 'continuous',  # continuous or periodic
}

# Results Tracking (from case study)
BASELINE_METRICS = {
    'transport_cost_pct_revenue': 14.0,
    'vehicle_utilization': 58.0,
    'delivery_sla_compliance': 82.0,
    'inventory_carrying_cost_pct': 100.0,  # Baseline = 100%
}

TARGET_METRICS = {
    'transport_cost_pct_revenue': 10.0,
    'vehicle_utilization': 82.0,
    'delivery_sla_compliance': 96.0,
    'inventory_carrying_cost_pct': 81.0,  # 19% reduction
}

# ABC Analysis Parameters
ABC_PARAMS = {
    'class_a_threshold': 0.80,  # Top 20% items contribute 80% value
    'class_b_threshold': 0.95,  # Next 30% items contribute 15% value
    'class_a_service_level': 0.98,
    'class_b_service_level': 0.95,
    'class_c_service_level': 0.90,
}
