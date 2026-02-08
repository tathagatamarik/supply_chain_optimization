"""
Main Runner Script - Supply Chain Optimization Complete Workflow
Demonstrates end-to-end execution of all optimization modules
"""

import pandas as pd
import numpy as np
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

from config import *
from data_generator import DataGenerator, calculate_baseline_costs
from network_optimizer import NetworkDesignOptimizer
from inventory_optimizer import InventoryOptimizer
from vrp_solver import VRPSolver
from monte_carlo import MonteCarloSimulator


def print_header(text):
    """Print formatted header"""
    print("\n" + "="*70)
    print(f"  {text}")
    print("="*70 + "\n")


def print_section(text):
    """Print formatted section"""
    print("\n" + "-"*70)
    print(f"  {text}")
    print("-"*70)


def save_results_to_excel(data, results, filename="optimization_results.xlsx"):
    """Save all results to Excel file"""
    print(f"\n Saving results to {filename}...")
    
    with pd.ExcelWriter(filename, engine='xlsxwriter') as writer:
        # Data summaries
        data['warehouses'].to_excel(writer, sheet_name='Warehouses', index=False)
        data['retail_points'].to_excel(writer, sheet_name='Retail_Points', index=False)
        data['vehicles'].to_excel(writer, sheet_name='Vehicles', index=False)
        data['products'].to_excel(writer, sheet_name='Products', index=False)
        
        # Network optimization results
        if 'network' in results:
            results['network']['summary'].to_excel(
                writer, sheet_name='Network_Summary', index=False
            )
            pd.DataFrame([results['network']['costs']]).to_excel(
                writer, sheet_name='Network_Costs', index=False
            )
        
        # Inventory optimization results
        if 'inventory' in results:
            results['inventory']['policy'].to_excel(
                writer, sheet_name='Inventory_Policy', index=False
            )
            pd.DataFrame([results['inventory']['metrics']]).to_excel(
                writer, sheet_name='Inventory_Metrics', index=False
            )
        
        # VRP results
        if 'vrp' in results:
            results['vrp']['routes'].to_excel(
                writer, sheet_name='VRP_Routes', index=False
            )
            pd.DataFrame([results['vrp']['metrics']]).to_excel(
                writer, sheet_name='VRP_Metrics', index=False
            )
        
        # Simulation results
        if 'simulation' in results:
            sim_data = results['simulation']
            sim_summary = pd.DataFrame({
                'Metric': list(sim_data.keys())[:12],  # First 12 summary metrics
                'Value': [sim_data[k] for k in list(sim_data.keys())[:12]]
            })
            sim_summary.to_excel(writer, sheet_name='Simulation_Summary', index=False)
    
    print(f" Results saved successfully!")


def main():
    """Execute complete supply chain optimization workflow"""
    
    start_time = datetime.now()
    
    print_header(" SUPPLY CHAIN OPTIMIZATION - COMPLETE WORKFLOW")
    print(f"Started at: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Initialize results storage
    results = {}
    
    # =========================================================================
    # STEP 1: DATA GENERATION
    # =========================================================================
    print_header("STEP 1: DATA GENERATION")
    
    generator = DataGenerator(seed=42)
    data = generator.generate_complete_dataset()
    
    print("\n Generated Data Summary:")
    print(f"  Warehouses: {len(data['warehouses'])}")
    print(f"  Retail Points: {len(data['retail_points'])}")
    print(f"  Vehicles: {len(data['vehicles'])}")
    print(f"  Products: {len(data['products'])}")
    print(f"  Demand Time Series: {data['demand_data'].shape}")
    
    # Calculate baseline costs
    print_section("Baseline Performance")
    baseline = calculate_baseline_costs(data)
    
    for key, value in baseline.items():
        if 'pct' in key:
            print(f"  {key.replace('_', ' ').title()}: {value:.2f}%")
        else:
            print(f"  {key.replace('_', ' ').title()}: ${value:,.0f}")
    
    # =========================================================================
    # STEP 2: NETWORK DESIGN OPTIMIZATION
    # =========================================================================
    print_header("STEP 2: NETWORK DESIGN OPTIMIZATION (MILP)")
    
    network_optimizer = NetworkDesignOptimizer(data)
    network_results = network_optimizer.solve(time_limit=180)
    
    if network_results['status'] == 'Optimal':
        costs = network_optimizer.calculate_cost_breakdown()
        summary = network_optimizer.generate_summary_report()
        
        print_section("Network Optimization Results")
        print(f"  Warehouses Opened: {network_results['num_open_warehouses']} / {len(data['warehouses'])}")
        print(f"  Total Cost: ${costs['total_cost']:,.0f}")
        print(f"  Transport % Revenue: {costs['transport_pct_revenue']:.2f}%")
        print(f"  Average Utilization: {summary['utilization_pct'].mean():.1f}%")
        
        # Store results
        results['network'] = {
            'results': network_results,
            'costs': costs,
            'summary': summary
        }
        
        # Calculate improvement
        baseline_transport_pct = baseline['transport_pct_revenue']
        improvement = ((baseline_transport_pct - costs['transport_pct_revenue']) / 
                      baseline_transport_pct) * 100
        print(f"\n   Transport Cost Improvement: {improvement:.1f}%")
    
    # =========================================================================
    # STEP 3: INVENTORY OPTIMIZATION
    # =========================================================================
    print_header("STEP 3: MULTI-ECHELON INVENTORY OPTIMIZATION")
    
    inventory_optimizer = InventoryOptimizer(data)
    
    # Standard optimization
    print_section("Standard Inventory Policy")
    inventory_policy = inventory_optimizer.optimize_inventory_policy(service_level=0.95)
    
    # ABC analysis
    print_section("ABC Analysis-Based Optimization")
    abc_policy = inventory_optimizer.abc_analysis_optimization()
    
    # Risk pooling
    print_section("Risk Pooling Analysis")
    pooling = inventory_optimizer.risk_pooling_analysis()
    
    # Calculate metrics
    metrics = inventory_optimizer.calculate_inventory_metrics()
    
    print_section("Inventory Optimization Results")
    print(f"  Total Inventory Value: ${metrics['total_inventory_value']:,.0f}")
    print(f"  Total Holding Cost: ${metrics['total_holding_cost']:,.0f}")
    print(f"  Inventory Turnover: {metrics['inventory_turnover']:.2f}x")
    print(f"  Days of Supply: {metrics['days_of_supply']:.1f}")
    print(f"  Fill Rate: {metrics['fill_rate_pct']:.1f}%")
    print(f"\n  Risk Pooling Benefits:")
    print(f"    CV Reduction: {pooling['cv_reduction_pct']:.1f}%")
    print(f"    Safety Stock Reduction: {pooling['safety_stock_reduction_pct']:.1f}%")
    print(f"    Annual Savings: ${pooling['annual_cost_savings']:,.0f}")
    
    # Store results
    results['inventory'] = {
        'policy': inventory_policy,
        'abc_policy': abc_policy,
        'pooling': pooling,
        'metrics': metrics
    }
    
    # =========================================================================
    # STEP 4: VEHICLE ROUTING OPTIMIZATION
    # =========================================================================
    print_header("STEP 4: VEHICLE ROUTING PROBLEM (CVRPTW)")
    
    # Solve VRP for first warehouse with sample of customers
    vrp_solver = VRPSolver(data, warehouse_id=0)
    routes = vrp_solver.solve(sample_size=200)
    
    vrp_metrics = vrp_solver.calculate_vrp_metrics()
    routes_df = vrp_solver.get_route_dataframe()
    
    print_section("VRP Results")
    print(f"  Number of Routes: {vrp_metrics['num_routes']}")
    print(f"  Total Distance: {vrp_metrics['total_distance']:,.0f} miles")
    print(f"  Average Distance per Route: {vrp_metrics['avg_distance_per_route']:,.0f} miles")
    print(f"  Total Cost: ${vrp_metrics['total_cost']:,.0f}")
    print(f"  Cost per Mile: ${vrp_metrics['cost_per_mile']:.2f}")
    print(f"  Average Utilization: {vrp_metrics['avg_utilization_pct']:.1f}%")
    print(f"  Customers Served: {vrp_metrics['customers_served']}")
    
    # Store results
    results['vrp'] = {
        'routes': routes_df,
        'metrics': vrp_metrics
    }
    
    # =========================================================================
    # STEP 5: MONTE CARLO SIMULATION
    # =========================================================================
    print_header("STEP 5: MONTE CARLO SIMULATION")
    
    simulator = MonteCarloSimulator(data)
    sim_results = simulator.run_simulation(
        num_simulations=5000,
        num_days=365,
        verbose=True
    )
    
    # Risk analysis
    print_section("Risk Analysis")
    risk = simulator.risk_analysis()
    
    print(f"  Value at Risk (95%): ${risk['var_95_pct']:,.0f}")
    print(f"  Conditional VaR (95%): ${risk['cvar_95_pct']:,.0f}")
    print(f"  Prob. Exceed 120% Cost: {risk['prob_exceed_120pct_cost']*100:.2f}%")
    print(f"  Prob. Below Service Target: {risk['prob_below_service_target']*100:.2f}%")
    print(f"  Cost Volatility: {risk['cost_volatility']:.4f}")
    
    # Sensitivity analysis
    print_section("Sensitivity Analysis - Service Level")
    sensitivity = simulator.sensitivity_analysis(
        parameter='service_level',
        values=[0.90, 0.92, 0.94, 0.95, 0.96, 0.98]
    )
    print(sensitivity.to_string(index=False))
    
    # Store results
    results['simulation'] = sim_results
    results['risk'] = risk
    results['sensitivity'] = sensitivity
    
    # =========================================================================
    # FINAL SUMMARY
    # =========================================================================
    print_header(" OPTIMIZATION SUMMARY - KEY ACHIEVEMENTS")
    
    print("\n Performance Improvements:")
    print(f"  ├─ Transportation Cost: {costs['transport_pct_revenue']:.2f}% of revenue")
    print(f"  │  (Baseline: {baseline['transport_pct_revenue']:.2f}%)")
    print(f"  ├─ Inventory Efficiency: {metrics['inventory_turnover']:.2f}x turnover")
    print(f"  ├─ Vehicle Utilization: {vrp_metrics['avg_utilization_pct']:.1f}%")
    print(f"  ├─ Service Level: {sim_results['fill_rate_mean']*100:.2f}% fill rate")
    print(f"  └─ Risk Management: {risk['prob_below_service_target']*100:.2f}% risk of service failure")
    
    print("\n Financial Impact:")
    total_savings = (
        baseline['transport_cost'] - costs['total_cost'] +
        pooling['annual_cost_savings']
    )
    print(f"  ├─ Network Optimization Savings: ${baseline['transport_cost'] - costs['total_cost']:,.0f}")
    print(f"  ├─ Inventory Optimization Savings: ${pooling['annual_cost_savings']:,.0f}")
    print(f"  ├─ Total Estimated Annual Savings: ${total_savings:,.0f}")
    print(f"  └─ Target from Case Study: $12,300,000")
    
    # =========================================================================
    # SAVE RESULTS
    # =========================================================================
    print_section("Saving Results")
    save_results_to_excel(data, results)
    
    # =========================================================================
    # COMPLETION
    # =========================================================================
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()
    
    print_header(" OPTIMIZATION WORKFLOW COMPLETED")
    print(f"Started: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Ended: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Duration: {duration/60:.1f} minutes ({duration:.0f} seconds)")
    
    print("\n Output Files:")
    print("  ├─ optimization_results.xlsx (All results)")
    print("  └─ Console output (Detailed metrics)")
    
    print("\n Next Steps:")
    print("  ├─ Review optimization_results.xlsx for detailed analysis")
    print("  ├─ Run 'streamlit run streamlit_app.py' for interactive dashboard")
    print("  └─ Customize parameters in config.py for different scenarios")
    
    print("\n" + "="*70)
    print("  Thank you for using Supply Chain Optimization System!")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
