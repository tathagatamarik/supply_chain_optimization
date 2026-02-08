"""
Monte Carlo Simulation for Supply Chain Uncertainty Analysis
Evaluates network performance under demand variability and disruptions
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple
from scipy import stats
from tqdm import tqdm
from config import *


class MonteCarloSimulator:
    """Monte Carlo simulation for supply chain performance under uncertainty"""
    
    def __init__(self, data: Dict, optimization_results: Dict = None):
        """
        Initialize Monte Carlo simulator
        
        Args:
            data: Dictionary containing supply chain data
            optimization_results: Results from network/inventory optimization
        """
        self.data = data
        self.optimization_results = optimization_results
        self.simulation_results = None
    
    def simulate_demand_scenario(self, 
                                 num_days: int = 365) -> np.ndarray:
        """
        Simulate demand scenario with uncertainty
        
        Args:
            num_days: Number of days to simulate
            
        Returns:
            demand_matrix: Simulated demand (days x retail_points)
        """
        n_retail = len(self.data['retail_points'])
        demand_matrix = np.zeros((num_days, n_retail))
        
        for i, row in self.data['retail_points'].iterrows():
            mean_demand = row['avg_daily_demand']
            std_demand = row['demand_std_dev']
            
            # Simulate with seasonal component and random variation
            seasonal = DEMAND_PARAMS['seasonal_amplitude'] * np.sin(
                2 * np.pi * np.arange(num_days) / 365
            )
            
            # Add random noise
            noise = np.random.normal(0, std_demand, num_days)
            
            # Generate demand (non-negative)
            daily_demand = np.maximum(0, mean_demand * (1 + seasonal) + noise)
            demand_matrix[:, i] = daily_demand
        
        return demand_matrix
    
    def simulate_service_level(self,
                               demand_matrix: np.ndarray,
                               safety_stock: np.ndarray,
                               reorder_point: np.ndarray) -> Tuple[float, np.ndarray]:
        """
        Simulate service level achievement
        
        Args:
            demand_matrix: Simulated demand
            safety_stock: Safety stock levels
            reorder_point: Reorder points
            
        Returns:
            fill_rate: Overall fill rate
            stockouts: Array of stockout incidents
        """
        num_days, n_retail = demand_matrix.shape
        inventory = safety_stock.copy()  # Start with safety stock
        stockouts = np.zeros(n_retail)
        total_demand = 0
        satisfied_demand = 0
        
        for day in range(num_days):
            daily_demand = demand_matrix[day, :]
            total_demand += daily_demand.sum()
            
            # Check for stockouts
            available = np.minimum(inventory, daily_demand)
            satisfied_demand += available.sum()
            stockouts += (daily_demand > inventory).astype(int)
            
            # Update inventory
            inventory -= available
            
            # Replenishment (simplified - immediate if below reorder point)
            replenish = (inventory < reorder_point)
            inventory[replenish] = safety_stock[replenish] + reorder_point[replenish]
        
        fill_rate = satisfied_demand / total_demand if total_demand > 0 else 1.0
        
        return fill_rate, stockouts
    
    def simulate_transportation_disruptions(self,
                                           num_days: int = 365,
                                           disruption_prob: float = 0.05) -> Dict:
        """
        Simulate transportation disruptions and their impact
        
        Args:
            num_days: Number of days to simulate
            disruption_prob: Probability of disruption per day
            
        Returns:
            disruption_results: Dictionary of disruption impacts
        """
        # Generate disruption events
        disruptions = np.random.random(num_days) < disruption_prob
        num_disruptions = disruptions.sum()
        
        # Impact of disruptions
        delay_days = np.random.poisson(2, num_disruptions)  # Average 2-day delay
        extra_cost_pct = np.random.uniform(0.2, 0.5, num_disruptions)  # 20-50% extra cost
        
        # Calculate impacts
        baseline_cost = (
            NETWORK_CONFIG['annual_volume'] * 
            BASELINE_METRICS['transport_cost_pct_revenue'] / 100
        )
        
        disruption_cost = (baseline_cost / 365) * extra_cost_pct.sum()
        avg_delay = delay_days.mean() if num_disruptions > 0 else 0
        
        results = {
            'num_disruptions': num_disruptions,
            'disruption_rate': num_disruptions / num_days,
            'avg_delay_days': avg_delay,
            'total_disruption_cost': disruption_cost,
            'cost_per_disruption': disruption_cost / num_disruptions if num_disruptions > 0 else 0
        }
        
        return results
    
    def run_simulation(self, 
                      num_simulations: int = None,
                      num_days: int = 365,
                      verbose: bool = True) -> Dict:
        """
        Run Monte Carlo simulation
        
        Args:
            num_simulations: Number of simulation runs
            num_days: Days per simulation
            verbose: Print progress
            
        Returns:
            results: Dictionary of simulation results
        """
        if num_simulations is None:
            num_simulations = SIMULATION_PARAMS['num_simulations']
        
        print(f"\n{'='*60}")
        print(f"MONTE CARLO SIMULATION")
        print(f"{'='*60}")
        print(f"Simulations: {num_simulations}")
        print(f"Days per simulation: {num_days}")
        print(f"{'='*60}\n")
        
        # Storage for results
        fill_rates = []
        total_costs = []
        stockout_counts = []
        transportation_costs = []
        inventory_costs = []
        disruption_impacts = []
        
        # Run simulations
        iterator = tqdm(range(num_simulations), desc="Running simulations") if verbose else range(num_simulations)
        
        for sim in iterator:
            # Simulate demand
            demand_matrix = self.simulate_demand_scenario(num_days)
            
            # Simulate service levels
            n_retail = len(self.data['retail_points'])
            # Simplified safety stock and reorder points
            safety_stock = (
                self.data['retail_points']['avg_daily_demand'].values * 
                INVENTORY_PARAMS['safety_stock_factor'] *
                np.sqrt(INVENTORY_PARAMS['lead_time_days'])
            )
            reorder_point = (
                self.data['retail_points']['avg_daily_demand'].values *
                INVENTORY_PARAMS['lead_time_days'] + safety_stock
            )
            
            fill_rate, stockouts = self.simulate_service_level(
                demand_matrix, safety_stock, reorder_point
            )
            fill_rates.append(fill_rate)
            stockout_counts.append(stockouts.sum())
            
            # Calculate costs
            total_demand = demand_matrix.sum()
            
            # Transportation cost (with variation)
            trans_cost_variation = np.random.normal(1.0, 0.1)  # ±10% variation
            transport_cost = (
                total_demand * COST_PARAMS['transport_cost_per_unit'] *
                trans_cost_variation
            )
            transportation_costs.append(transport_cost)
            
            # Inventory cost
            avg_inventory = safety_stock.sum() * (1 + np.random.uniform(-0.2, 0.2))
            inventory_cost = (
                avg_inventory * COST_PARAMS['unit_product_value'] *
                COST_PARAMS['holding_cost_rate'] * (num_days / 365)
            )
            inventory_costs.append(inventory_cost)
            
            # Simulate disruptions
            disruption_result = self.simulate_transportation_disruptions(num_days)
            disruption_impacts.append(disruption_result['total_disruption_cost'])
            
            # Total cost
            total_cost = transport_cost + inventory_cost + disruption_result['total_disruption_cost']
            total_costs.append(total_cost)
        
        # Calculate statistics
        confidence_level = SIMULATION_PARAMS['confidence_level']
        alpha = 1 - confidence_level
        
        results = {
            'num_simulations': num_simulations,
            'num_days': num_days,
            
            # Fill rate statistics
            'fill_rate_mean': np.mean(fill_rates),
            'fill_rate_std': np.std(fill_rates),
            'fill_rate_ci_lower': np.percentile(fill_rates, alpha/2 * 100),
            'fill_rate_ci_upper': np.percentile(fill_rates, (1-alpha/2) * 100),
            'fill_rate_min': np.min(fill_rates),
            'fill_rate_max': np.max(fill_rates),
            
            # Cost statistics
            'cost_mean': np.mean(total_costs),
            'cost_std': np.std(total_costs),
            'cost_ci_lower': np.percentile(total_costs, alpha/2 * 100),
            'cost_ci_upper': np.percentile(total_costs, (1-alpha/2) * 100),
            'cost_min': np.min(total_costs),
            'cost_max': np.max(total_costs),
            
            # Stockout statistics
            'stockout_mean': np.mean(stockout_counts),
            'stockout_std': np.std(stockout_counts),
            
            # Component costs
            'transport_cost_mean': np.mean(transportation_costs),
            'inventory_cost_mean': np.mean(inventory_costs),
            'disruption_cost_mean': np.mean(disruption_impacts),
            
            # Raw data for plotting
            'fill_rates': fill_rates,
            'total_costs': total_costs,
            'stockout_counts': stockout_counts,
            'transportation_costs': transportation_costs,
            'inventory_costs': inventory_costs
        }
        
        self.simulation_results = results
        
        # Print summary
        print(f"\n{'='*60}")
        print("SIMULATION RESULTS")
        print(f"{'='*60}")
        print(f"Fill Rate: {results['fill_rate_mean']*100:.2f}% " +
              f"(95% CI: [{results['fill_rate_ci_lower']*100:.2f}%, " +
              f"{results['fill_rate_ci_upper']*100:.2f}%])")
        print(f"Total Cost: ${results['cost_mean']:,.0f} " +
              f"(95% CI: [${results['cost_ci_lower']:,.0f}, " +
              f"${results['cost_ci_upper']:,.0f}])")
        print(f"Stockouts: {results['stockout_mean']:.0f} incidents " +
              f"(σ = {results['stockout_std']:.0f})")
        print(f"{'='*60}\n")
        
        return results
    
    def sensitivity_analysis(self, 
                           parameter: str,
                           values: List[float]) -> pd.DataFrame:
        """
        Perform sensitivity analysis on a parameter
        
        Args:
            parameter: Parameter name to vary
            values: List of values to test
            
        Returns:
            sensitivity_df: DataFrame with sensitivity results
        """
        print(f"\nPerforming sensitivity analysis on {parameter}...")
        
        results = []
        
        for value in tqdm(values, desc="Testing values"):
            # Temporarily modify parameter
            if parameter == 'service_level':
                SERVICE_PARAMS['target_service_level'] = value
            elif parameter == 'lead_time':
                INVENTORY_PARAMS['lead_time_days'] = int(value)
            elif parameter == 'holding_cost_rate':
                COST_PARAMS['holding_cost_rate'] = value
            
            # Run simulation (fewer iterations for speed)
            sim_results = self.run_simulation(
                num_simulations=1000,
                num_days=365,
                verbose=False
            )
            
            results.append({
                'parameter_value': value,
                'fill_rate': sim_results['fill_rate_mean'],
                'cost': sim_results['cost_mean'],
                'stockouts': sim_results['stockout_mean']
            })
        
        sensitivity_df = pd.DataFrame(results)
        
        print(f"✓ Sensitivity analysis complete")
        
        return sensitivity_df
    
    def risk_analysis(self) -> Dict:
        """
        Perform risk analysis on simulation results
        
        Returns:
            risk_metrics: Dictionary of risk metrics
        """
        if self.simulation_results is None:
            print("No simulation results available. Running simulation...")
            self.run_simulation()
        
        results = self.simulation_results
        
        # Calculate Value at Risk (VaR) and Conditional Value at Risk (CVaR)
        costs = np.array(results['total_costs'])
        var_95 = np.percentile(costs, 95)
        cvar_95 = costs[costs >= var_95].mean()
        
        # Calculate probability of exceeding thresholds
        cost_threshold = results['cost_mean'] * 1.2  # 20% above mean
        prob_exceed = (costs > cost_threshold).mean()
        
        # Service level risk
        fill_rates = np.array(results['fill_rates'])
        prob_below_target = (fill_rates < SERVICE_PARAMS['target_service_level']).mean()
        
        risk_metrics = {
            'var_95_pct': var_95,
            'cvar_95_pct': cvar_95,
            'prob_exceed_120pct_cost': prob_exceed,
            'prob_below_service_target': prob_below_target,
            'cost_volatility': results['cost_std'] / results['cost_mean'],
            'downside_deviation': np.sqrt(np.mean(
                np.maximum(0, results['cost_mean'] - costs)**2
            ))
        }
        
        return risk_metrics
    
    def scenario_comparison(self, scenarios: Dict[str, Dict]) -> pd.DataFrame:
        """
        Compare multiple optimization scenarios
        
        Args:
            scenarios: Dictionary of scenario configurations
            
        Returns:
            comparison_df: DataFrame comparing scenarios
        """
        print(f"\nComparing {len(scenarios)} scenarios...")
        
        comparison_results = []
        
        for scenario_name, config in scenarios.items():
            print(f"\nSimulating scenario: {scenario_name}")
            
            # Apply scenario configuration
            for param, value in config.items():
                if param in COST_PARAMS:
                    COST_PARAMS[param] = value
                elif param in SERVICE_PARAMS:
                    SERVICE_PARAMS[param] = value
                elif param in INVENTORY_PARAMS:
                    INVENTORY_PARAMS[param] = value
            
            # Run simulation
            results = self.run_simulation(
                num_simulations=2000,
                verbose=False
            )
            
            risk_metrics = self.risk_analysis()
            
            comparison_results.append({
                'scenario': scenario_name,
                'fill_rate': results['fill_rate_mean'],
                'total_cost': results['cost_mean'],
                'cost_std': results['cost_std'],
                'stockouts': results['stockout_mean'],
                'var_95': risk_metrics['var_95_pct'],
                'prob_exceed_cost': risk_metrics['prob_exceed_120pct_cost'],
                'prob_below_service': risk_metrics['prob_below_service_target']
            })
        
        comparison_df = pd.DataFrame(comparison_results)
        
        print("\n" + "="*60)
        print("SCENARIO COMPARISON")
        print("="*60)
        print(comparison_df.to_string(index=False))
        
        return comparison_df


if __name__ == "__main__":
    # Test Monte Carlo simulation
    from data_generator import DataGenerator
    
    generator = DataGenerator(seed=42)
    data = generator.generate_complete_dataset()
    
    print("\n" + "="*60)
    print("MONTE CARLO SIMULATION TEST")
    print("="*60)
    
    simulator = MonteCarloSimulator(data)
    
    # Run simulation
    results = simulator.run_simulation(num_simulations=5000, num_days=365)
    
    # Risk analysis
    print("\n" + "="*60)
    print("RISK ANALYSIS")
    print("="*60)
    risk = simulator.risk_analysis()
    for key, value in risk.items():
        if 'prob' in key:
            print(f"{key}: {value*100:.2f}%")
        elif 'pct' in key:
            print(f"{key}: ${value:,.0f}")
        else:
            print(f"{key}: {value:.4f}")
    
    # Sensitivity analysis
    print("\n")
    sensitivity = simulator.sensitivity_analysis(
        parameter='service_level',
        values=[0.90, 0.92, 0.94, 0.95, 0.96, 0.98]
    )
    print("\nSensitivity Analysis Results:")
    print(sensitivity)
