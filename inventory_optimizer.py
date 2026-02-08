"""
Multi-Echelon Inventory Optimization
Determines optimal safety stock and reorder points across the network
"""

import numpy as np
import pandas as pd
from scipy import stats
from typing import Dict, Tuple, List
from config import *


class InventoryOptimizer:
    """Multi-echelon inventory optimization using stochastic models"""
    
    def __init__(self, data: Dict):
        """
        Initialize inventory optimizer
        
        Args:
            data: Dictionary containing demand_data, retail_points, products
        """
        self.data = data
        self.demand_data = data['demand_data']
        self.retail_points = data['retail_points']
        self.products = data['products'] if 'products' in data else None
        self.optimization_results = None
    
    def calculate_demand_statistics(self) -> pd.DataFrame:
        """
        Calculate demand mean and standard deviation for each location
        
        Returns:
            stats_df: DataFrame with demand statistics
        """
        stats_data = []
        
        for col in self.demand_data.columns:
            retail_id = int(col.split('_')[1])
            demand_series = self.demand_data[col]
            
            stats_data.append({
                'retail_id': retail_id,
                'mean_demand': demand_series.mean(),
                'std_demand': demand_series.std(),
                'cv': demand_series.std() / demand_series.mean() if demand_series.mean() > 0 else 0,
                'max_demand': demand_series.max(),
                'min_demand': demand_series.min()
            })
        
        return pd.DataFrame(stats_data)
    
    def calculate_safety_stock(self,
                               mean_demand: float,
                               std_demand: float,
                               service_level: float,
                               lead_time_days: int) -> Tuple[float, float]:
        """
        Calculate safety stock and reorder point
        
        Args:
            mean_demand: Average daily demand
            std_demand: Standard deviation of demand
            service_level: Target service level (e.g., 0.95)
            lead_time_days: Lead time in days
            
        Returns:
            safety_stock: Safety stock units
            reorder_point: Reorder point units
        """
        # Z-score for service level
        z_score = stats.norm.ppf(service_level)
        
        # Demand during lead time
        lead_time_demand = mean_demand * lead_time_days
        
        # Standard deviation during lead time (assuming independence)
        lead_time_std = std_demand * np.sqrt(lead_time_days)
        
        # Safety stock
        safety_stock = z_score * lead_time_std
        
        # Reorder point
        reorder_point = lead_time_demand + safety_stock
        
        return safety_stock, reorder_point
    
    def calculate_economic_order_quantity(self,
                                         annual_demand: float,
                                         ordering_cost: float,
                                         holding_cost: float) -> float:
        """
        Calculate Economic Order Quantity (EOQ)
        
        Args:
            annual_demand: Annual demand units
            ordering_cost: Cost per order
            holding_cost: Annual holding cost per unit
            
        Returns:
            eoq: Economic order quantity
        """
        if holding_cost > 0:
            eoq = np.sqrt((2 * annual_demand * ordering_cost) / holding_cost)
            return eoq
        return 0
    
    def optimize_inventory_policy(self, 
                                  service_level: float = None) -> pd.DataFrame:
        """
        Optimize inventory policy for all locations
        
        Args:
            service_level: Target service level (uses config default if None)
            
        Returns:
            policy_df: DataFrame with optimized inventory policy
        """
        if service_level is None:
            service_level = SERVICE_PARAMS['target_service_level']
        
        print(f"Optimizing inventory policy (service level: {service_level*100:.0f}%)...")
        
        # Get demand statistics
        demand_stats = self.calculate_demand_statistics()
        
        # Calculate inventory policy for each location
        policies = []
        
        for _, row in demand_stats.iterrows():
            retail_id = row['retail_id']
            mean_demand = row['mean_demand']
            std_demand = row['std_demand']
            
            # Calculate safety stock and reorder point
            safety_stock, reorder_point = self.calculate_safety_stock(
                mean_demand,
                std_demand,
                service_level,
                INVENTORY_PARAMS['lead_time_days']
            )
            
            # Calculate EOQ
            annual_demand = mean_demand * 365
            ordering_cost = COST_PARAMS['fixed_warehouse_cost'] / 100  # Simplified
            holding_cost = COST_PARAMS['unit_product_value'] * COST_PARAMS['holding_cost_rate']
            
            eoq = self.calculate_economic_order_quantity(
                annual_demand,
                ordering_cost,
                holding_cost
            )
            
            # Calculate average inventory
            cycle_stock = eoq / 2
            avg_inventory = cycle_stock + safety_stock
            
            # Calculate inventory costs
            holding_cost_annual = avg_inventory * holding_cost
            ordering_cost_annual = (annual_demand / eoq) * ordering_cost if eoq > 0 else 0
            total_cost = holding_cost_annual + ordering_cost_annual
            
            policies.append({
                'retail_id': retail_id,
                'mean_demand': mean_demand,
                'std_demand': std_demand,
                'safety_stock': safety_stock,
                'reorder_point': reorder_point,
                'eoq': eoq,
                'cycle_stock': cycle_stock,
                'avg_inventory': avg_inventory,
                'holding_cost_annual': holding_cost_annual,
                'ordering_cost_annual': ordering_cost_annual,
                'total_cost_annual': total_cost,
                'service_level': service_level
            })
        
        policy_df = pd.DataFrame(policies)
        self.optimization_results = policy_df
        
        print(f"✓ Optimized inventory policy for {len(policy_df)} locations")
        print(f"  Total Safety Stock: {policy_df['safety_stock'].sum():,.0f} units")
        print(f"  Total Avg Inventory: {policy_df['avg_inventory'].sum():,.0f} units")
        print(f"  Total Annual Cost: ${policy_df['total_cost_annual'].sum():,.0f}")
        
        return policy_df
    
    def abc_analysis_optimization(self) -> pd.DataFrame:
        """
        Optimize inventory using ABC analysis with differentiated service levels
        
        Returns:
            abc_policy_df: DataFrame with ABC-specific inventory policies
        """
        if self.products is None:
            print("Warning: Product data not available. Using uniform service levels.")
            return self.optimize_inventory_policy()
        
        print("Performing ABC analysis-based inventory optimization...")
        
        policies = []
        demand_stats = self.calculate_demand_statistics()
        
        # Simulate product assignments to locations (simplified)
        for _, retail_row in demand_stats.iterrows():
            for _, product_row in self.products.iterrows():
                abc_class = product_row['abc_class']
                service_level = product_row['target_service_level']
                
                # Scale demand by product contribution
                product_fraction = product_row['annual_volume'] / self.products['annual_volume'].sum()
                mean_demand = retail_row['mean_demand'] * product_fraction
                std_demand = retail_row['std_demand'] * product_fraction
                
                if mean_demand < 0.1:  # Skip very low demand items
                    continue
                
                # Calculate safety stock
                safety_stock, reorder_point = self.calculate_safety_stock(
                    mean_demand,
                    std_demand,
                    service_level,
                    INVENTORY_PARAMS['lead_time_days']
                )
                
                # Calculate costs
                holding_cost = product_row['holding_cost']
                avg_inventory = safety_stock + (mean_demand * INVENTORY_PARAMS['review_period_days'] / 2)
                annual_cost = avg_inventory * holding_cost
                
                policies.append({
                    'retail_id': retail_row['retail_id'],
                    'product_id': product_row['product_id'],
                    'abc_class': abc_class,
                    'service_level': service_level,
                    'mean_demand': mean_demand,
                    'std_demand': std_demand,
                    'safety_stock': safety_stock,
                    'reorder_point': reorder_point,
                    'avg_inventory': avg_inventory,
                    'annual_cost': annual_cost
                })
        
        abc_policy_df = pd.DataFrame(policies)
        
        print(f"✓ ABC-based optimization complete")
        print(f"  Class A items: {(abc_policy_df['abc_class']=='A').sum()}")
        print(f"  Class B items: {(abc_policy_df['abc_class']=='B').sum()}")
        print(f"  Class C items: {(abc_policy_df['abc_class']=='C').sum()}")
        print(f"  Total Annual Cost: ${abc_policy_df['annual_cost'].sum():,.0f}")
        
        return abc_policy_df
    
    def risk_pooling_analysis(self, 
                             network_results: Dict = None) -> Dict[str, float]:
        """
        Analyze benefits of risk pooling from network consolidation
        
        Args:
            network_results: Results from network optimization
            
        Returns:
            pooling_benefits: Dictionary of risk pooling metrics
        """
        print("Analyzing risk pooling benefits...")
        
        # Calculate total system demand statistics
        total_demand = self.demand_data.sum(axis=1)
        system_mean = total_demand.mean()
        system_std = total_demand.std()
        
        # Individual location statistics
        individual_means = [self.demand_data[col].mean() for col in self.demand_data.columns]
        individual_stds = [self.demand_data[col].std() for col in self.demand_data.columns]
        
        # Sum of individual standard deviations (no pooling)
        sum_individual_stds = np.sqrt(sum(s**2 for s in individual_stds))
        
        # Coefficient of variation reduction
        cv_individual = sum_individual_stds / sum(individual_means)
        cv_pooled = system_std / system_mean
        cv_reduction = ((cv_individual - cv_pooled) / cv_individual) * 100
        
        # Safety stock reduction from pooling
        z_score = stats.norm.ppf(SERVICE_PARAMS['target_service_level'])
        safety_stock_individual = z_score * sum_individual_stds * np.sqrt(INVENTORY_PARAMS['lead_time_days'])
        safety_stock_pooled = z_score * system_std * np.sqrt(INVENTORY_PARAMS['lead_time_days'])
        safety_stock_reduction = ((safety_stock_individual - safety_stock_pooled) / 
                                 safety_stock_individual) * 100
        
        # Cost savings from risk pooling
        holding_cost = COST_PARAMS['unit_product_value'] * COST_PARAMS['holding_cost_rate']
        cost_savings = (safety_stock_individual - safety_stock_pooled) * holding_cost
        
        results = {
            'cv_reduction_pct': cv_reduction,
            'safety_stock_reduction_pct': safety_stock_reduction,
            'safety_stock_savings_units': safety_stock_individual - safety_stock_pooled,
            'annual_cost_savings': cost_savings,
            'pooling_efficiency': (1 - (system_std / sum_individual_stds)) * 100
        }
        
        print(f"✓ Risk pooling analysis complete")
        print(f"  CV Reduction: {cv_reduction:.1f}%")
        print(f"  Safety Stock Reduction: {safety_stock_reduction:.1f}%")
        print(f"  Annual Cost Savings: ${cost_savings:,.0f}")
        
        return results
    
    def calculate_inventory_metrics(self) -> Dict[str, float]:
        """
        Calculate key inventory performance metrics
        
        Returns:
            metrics: Dictionary of inventory metrics
        """
        if self.optimization_results is None:
            print("No optimization results available. Running optimization...")
            self.optimize_inventory_policy()
        
        df = self.optimization_results
        
        # Calculate metrics
        total_inventory_value = (
            df['avg_inventory'].sum() * COST_PARAMS['unit_product_value']
        )
        
        total_holding_cost = df['holding_cost_annual'].sum()
        total_ordering_cost = df['ordering_cost_annual'].sum()
        
        annual_demand = df['mean_demand'].sum() * 365
        inventory_turnover = annual_demand / df['avg_inventory'].sum() if df['avg_inventory'].sum() > 0 else 0
        
        fill_rate = SERVICE_PARAMS['target_service_level'] * 100
        
        metrics = {
            'total_inventory_value': total_inventory_value,
            'total_holding_cost': total_holding_cost,
            'total_ordering_cost': total_ordering_cost,
            'total_inventory_cost': total_holding_cost + total_ordering_cost,
            'inventory_turnover': inventory_turnover,
            'days_of_supply': 365 / inventory_turnover if inventory_turnover > 0 else 0,
            'fill_rate_pct': fill_rate,
            'safety_stock_pct': (df['safety_stock'].sum() / df['avg_inventory'].sum()) * 100
        }
        
        return metrics
    
    def generate_summary_report(self) -> pd.DataFrame:
        """
        Generate summary report of inventory optimization
        
        Returns:
            summary: Aggregated summary statistics
        """
        if self.optimization_results is None:
            self.optimize_inventory_policy()
        
        summary = self.optimization_results.agg({
            'mean_demand': ['sum', 'mean', 'std'],
            'safety_stock': ['sum', 'mean', 'std'],
            'avg_inventory': ['sum', 'mean', 'std'],
            'total_cost_annual': 'sum'
        }).T
        
        summary.columns = ['Total', 'Mean', 'Std Dev']
        
        return summary


if __name__ == "__main__":
    # Test the inventory optimizer
    from data_generator import DataGenerator
    
    generator = DataGenerator(seed=42)
    data = generator.generate_complete_dataset()
    
    print("\n" + "="*60)
    print("MULTI-ECHELON INVENTORY OPTIMIZATION")
    print("="*60 + "\n")
    
    optimizer = InventoryOptimizer(data)
    
    # Standard optimization
    policy = optimizer.optimize_inventory_policy()
    
    # ABC analysis
    print("\n")
    abc_policy = optimizer.abc_analysis_optimization()
    
    # Risk pooling analysis
    print("\n")
    pooling = optimizer.risk_pooling_analysis()
    
    # Calculate metrics
    print("\n" + "="*60)
    print("INVENTORY METRICS")
    print("="*60)
    metrics = optimizer.calculate_inventory_metrics()
    for key, value in metrics.items():
        if 'pct' in key or 'rate' in key:
            print(f"{key}: {value:.2f}%")
        elif 'turnover' in key or 'days' in key:
            print(f"{key}: {value:.2f}")
        else:
            print(f"{key}: ${value:,.0f}")
