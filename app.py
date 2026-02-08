"""
Supply Chain Optimization - Streamlit Dashboard
Comprehensive interactive interface for all optimization modules
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import *
from data_generator import DataGenerator, calculate_baseline_costs
from network_optimizer import NetworkDesignOptimizer
from inventory_optimizer import InventoryOptimizer
from vrp_solver import VRPSolver
from monte_carlo import MonteCarloSimulator

# Page configuration
st.set_page_config(
    page_title="Supply Chain Optimization",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1F4E78;
        text-align: center;
        padding: 1rem 0;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1F4E78;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 2rem;
    }
</style>
""", unsafe_allow_html=True)


# Initialize session state
if 'data' not in st.session_state:
    st.session_state.data = None
if 'network_results' not in st.session_state:
    st.session_state.network_results = None
if 'inventory_results' not in st.session_state:
    st.session_state.inventory_results = None
if 'vrp_results' not in st.session_state:
    st.session_state.vrp_results = None
if 'simulation_results' not in st.session_state:
    st.session_state.simulation_results = None


def main():
    """Main application function"""
    
    # Header
    st.markdown('<div class="main-header"> Supply Chain Optimization Dashboard</div>', 
                unsafe_allow_html=True)
    st.markdown("### A Comprehensive Case Study: FMCG Distribution Network")
    st.markdown("---")
    
    # Sidebar
    with st.sidebar:
        st.image("https://via.placeholder.com/300x100/1F4E78/FFFFFF?text=Supply+Chain+Opt", 
                 use_container_width=True)
        st.title("Navigation")
        
        page = st.radio(
            "Select Module:",
            [" Overview", " Data Generation", " Network Design", 
             " Inventory Optimization", " Vehicle Routing", 
             " Monte Carlo Simulation", " Results Dashboard"]
        )
        
        st.markdown("---")
        st.markdown("### Case Study Metrics")
        st.metric("Transport Cost Reduction", "28%", delta="-4% of revenue")
        st.metric("Vehicle Utilization", "+42%", delta="58% → 82%")
        st.metric("Delivery SLA", "+35%", delta="82% → 96%")
        st.metric("Inventory Savings", "19%")
        st.metric("Annual Savings", "$12.3M", delta="8-month payback")
    
    # Page routing
    if page == " Overview":
        show_overview()
    elif page == " Data Generation":
        show_data_generation()
    elif page == " Network Design":
        show_network_design()
    elif page == " Inventory Optimization":
        show_inventory_optimization()
    elif page == " Vehicle Routing":
        show_vehicle_routing()
    elif page == " Monte Carlo Simulation":
        show_monte_carlo()
    elif page == " Results Dashboard":
        show_results_dashboard()


def show_overview():
    """Display overview page"""
    st.header(" Case Study Overview")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("""
        ### Client Profile: National FMCG Distribution Network
        
        This dashboard presents a comprehensive supply chain optimization case study for a major 
        Fast-Moving Consumer Goods (FMCG) distribution network.
        
        **Network Characteristics:**
        - 250+ warehouses nationwide
        - 5,000+ retail distribution points
        - 800+ delivery vehicles
        - $2 billion annual distribution volume
        - Complex multi-tier network
        
        **Core Challenges:**
        - Transportation costs at 14% of revenue (vs. 8-10% industry benchmark)
        - Inefficient route planning with low vehicle utilization (58%)
        - Stock imbalances causing simultaneous stockouts and excess inventory
        - Service level degradation (82% on-time delivery)
        """)
    
    with col2:
        st.markdown("### Optimization Approach")
        st.info("""
        **Mathematical Techniques:**
        1. Mixed Integer Linear Programming (MILP)
        2. Multi-Echelon Inventory Optimization
        3. Vehicle Routing Problem (CVRPTW)
        4. Monte Carlo Simulation
        """)
        
        st.success("""
        **Results Achieved:**
        - $12.3M annual savings
        - 8-month payback period
        - 28% transport cost reduction
        - 42% utilization improvement
        """)
    
    st.markdown("---")
    
    # Results visualization
    st.subheader("Key Performance Improvements")
    
    col1, col2, col3, col4 = st.columns(4)
    
    metrics = [
        ("Transportation Cost", BASELINE_METRICS['transport_cost_pct_revenue'], 
         TARGET_METRICS['transport_cost_pct_revenue'], "% of Revenue"),
        ("Vehicle Utilization", BASELINE_METRICS['vehicle_utilization'], 
         TARGET_METRICS['vehicle_utilization'], "%"),
        ("Delivery SLA", BASELINE_METRICS['delivery_sla_compliance'], 
         TARGET_METRICS['delivery_sla_compliance'], "%"),
        ("Inventory Carrying Cost", BASELINE_METRICS['inventory_carrying_cost_pct'], 
         TARGET_METRICS['inventory_carrying_cost_pct'], "Index")
    ]
    
    cols = [col1, col2, col3, col4]
    for col, (name, baseline, target, unit) in zip(cols, metrics):
        with col:
            improvement = ((baseline - target) / baseline) * 100 if baseline > target else ((target - baseline) / baseline) * 100
            
            fig = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=target,
                delta={'reference': baseline, 'increasing': {'color': "green"}, 
                       'decreasing': {'color': "red"}},
                title={'text': name},
                gauge={
                    'axis': {'range': [None, max(baseline, target) * 1.2]},
                    'bar': {'color': "#2E75B5"},
                    'steps': [
                        {'range': [0, baseline], 'color': "lightgray"},
                        {'range': [baseline, max(baseline, target) * 1.2], 'color': "#D5E8F0"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': baseline
                    }
                }
            ))
            fig.update_layout(height=250, margin=dict(l=20, r=20, t=50, b=20))
            st.plotly_chart(fig, use_container_width=True)


def show_data_generation():
    """Display data generation page"""
    st.header(" Data Generation")
    
    st.markdown("""
    Generate synthetic supply chain data based on the case study parameters.
    This includes warehouses, retail points, vehicles, demand patterns, and product catalog.
    """)
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("Generation Parameters")
        
        num_warehouses = st.slider("Number of Warehouses", 10, 300, 
                                   NETWORK_CONFIG['num_warehouses'])
        num_retail = st.slider("Number of Retail Points", 100, 5000, 
                              NETWORK_CONFIG['num_retail_points'])
        num_vehicles = st.slider("Number of Vehicles", 100, 1000, 
                                NETWORK_CONFIG['num_vehicles'])
        
        seed = st.number_input("Random Seed", value=42, step=1)
        
        if st.button(" Generate Data", type="primary"):
            with st.spinner("Generating supply chain data..."):
                # Update config temporarily
                NETWORK_CONFIG['num_warehouses'] = num_warehouses
                NETWORK_CONFIG['num_retail_points'] = num_retail
                NETWORK_CONFIG['num_vehicles'] = num_vehicles
                
                generator = DataGenerator(seed=seed)
                st.session_state.data = generator.generate_complete_dataset()
                
                st.success(" Data generated successfully!")
    
    with col2:
        if st.session_state.data is not None:
            st.subheader("Data Summary")
            
            data = st.session_state.data
            
            st.info(f"""
            **Generated Data:**
            - Warehouses: {len(data['warehouses'])}
            - Retail Points: {len(data['retail_points'])}
            - Vehicles: {len(data['vehicles'])}
            - Products: {len(data['products'])}
            - Demand Days: {len(data['demand_data'])}
            """)
            
            # Calculate baseline costs
            baseline = calculate_baseline_costs(data)
            
            st.subheader("Baseline Costs")
            for key, value in baseline.items():
                if 'pct' in key:
                    st.metric(key.replace('_', ' ').title(), f"{value:.2f}%")
                else:
                    st.metric(key.replace('_', ' ').title(), f"${value:,.0f}")
    
    if st.session_state.data is not None:
        st.markdown("---")
        st.subheader("Data Preview")
        
        tab1, tab2, tab3, tab4 = st.tabs(["Warehouses", "Retail Points", "Vehicles", "Demand"])
        
        with tab1:
            st.dataframe(st.session_state.data['warehouses'].head(20), use_container_width=True)
        
        with tab2:
            st.dataframe(st.session_state.data['retail_points'].head(20), use_container_width=True)
        
        with tab3:
            st.dataframe(st.session_state.data['vehicles'].head(20), use_container_width=True)
        
        with tab4:
            st.dataframe(st.session_state.data['demand_data'].head(20), use_container_width=True)


def show_network_design():
    """Display network design optimization page"""
    st.header(" Network Design Optimization (MILP)")
    
    if st.session_state.data is None:
        st.warning(" Please generate data first in the Data Generation module.")
        return
    
    st.markdown("""
    Optimize warehouse locations and demand assignments using Mixed Integer Linear Programming.
    Minimizes total costs while satisfying capacity and service constraints.
    """)
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("Optimization Settings")
        
        time_limit = st.slider("Time Limit (seconds)", 30, 600, 180)
        
        if st.button(" Run Optimization", type="primary"):
            with st.spinner("Running MILP optimization..."):
                optimizer = NetworkDesignOptimizer(st.session_state.data)
                st.session_state.network_results = optimizer.solve(time_limit=time_limit)
                
                if st.session_state.network_results['status'] == 'Optimal':
                    st.success(" Optimization completed successfully!")
                    
                    # Store additional results
                    st.session_state.network_optimizer = optimizer
                else:
                    st.error(f" Optimization failed: {st.session_state.network_results['status']}")
    
    with col2:
        if st.session_state.network_results is not None and st.session_state.network_results['status'] == 'Optimal':
            st.subheader("Optimization Results")
            
            results = st.session_state.network_results
            costs = st.session_state.network_optimizer.calculate_cost_breakdown()
            
            col_a, col_b, col_c = st.columns(3)
            
            with col_a:
                st.metric("Open Warehouses", 
                         f"{results['num_open_warehouses']} / {len(st.session_state.data['warehouses'])}")
            with col_b:
                st.metric("Total Cost", f"${costs['total_cost']:,.0f}")
            with col_c:
                st.metric("Transport % Revenue", f"{costs['transport_pct_revenue']:.2f}%")
            
            # Cost breakdown pie chart
            st.subheader("Cost Breakdown")
            
            fig = go.Figure(data=[go.Pie(
                labels=['Fixed Costs', 'Transport Costs', 'Distance Costs'],
                values=[costs['fixed_cost'], costs['transport_cost'], costs['distance_cost']],
                hole=0.3
            )])
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)
    
    if st.session_state.network_results is not None and st.session_state.network_results['status'] == 'Optimal':
        st.markdown("---")
        st.subheader("Warehouse Summary")
        
        summary = st.session_state.network_optimizer.generate_summary_report()
        st.dataframe(summary, use_container_width=True)
        
        # Warehouse utilization chart
        st.subheader("Warehouse Utilization")
        
        fig = px.bar(summary, x='warehouse_id', y='utilization_pct',
                    color='utilization_pct',
                    color_continuous_scale='Blues',
                    labels={'utilization_pct': 'Utilization %', 'warehouse_id': 'Warehouse ID'})
        fig.add_hline(y=80, line_dash="dash", line_color="red", 
                     annotation_text="Target: 80%")
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)


def show_inventory_optimization():
    """Display inventory optimization page"""
    st.header(" Multi-Echelon Inventory Optimization")
    
    if st.session_state.data is None:
        st.warning(" Please generate data first in the Data Generation module.")
        return
    
    st.markdown("""
    Optimize inventory policies across the network using stochastic models.
    Determines safety stock levels and reorder points for each location.
    """)
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("Optimization Settings")
        
        service_level = st.slider("Target Service Level", 0.90, 0.99, 0.95, 0.01)
        lead_time = st.slider("Lead Time (days)", 1, 10, 3)
        
        optimization_type = st.radio(
            "Optimization Type:",
            ["Standard", "ABC Analysis"]
        )
        
        if st.button(" Run Optimization", type="primary"):
            with st.spinner("Optimizing inventory policies..."):
                optimizer = InventoryOptimizer(st.session_state.data)
                
                if optimization_type == "Standard":
                    results = optimizer.optimize_inventory_policy(service_level=service_level)
                else:
                    results = optimizer.abc_analysis_optimization()
                
                st.session_state.inventory_results = results
                st.session_state.inventory_optimizer = optimizer
                
                st.success(" Inventory optimization completed!")
    
    with col2:
        if st.session_state.inventory_results is not None:
            st.subheader("Optimization Results")
            
            optimizer = st.session_state.inventory_optimizer
            metrics = optimizer.calculate_inventory_metrics()
            
            col_a, col_b, col_c, col_d = st.columns(4)
            
            with col_a:
                st.metric("Total Inventory", f"${metrics['total_inventory_value']:,.0f}")
            with col_b:
                st.metric("Holding Cost", f"${metrics['total_holding_cost']:,.0f}")
            with col_c:
                st.metric("Turnover", f"{metrics['inventory_turnover']:.2f}x")
            with col_d:
                st.metric("Fill Rate", f"{metrics['fill_rate_pct']:.1f}%")
            
            # Inventory distribution
            st.subheader("Safety Stock Distribution")
            
            results = st.session_state.inventory_results
            
            fig = go.Figure(data=[go.Histogram(
                x=results['safety_stock'],
                nbinsx=30,
                marker_color='#2E75B5'
            )])
            fig.update_layout(
                xaxis_title="Safety Stock (units)",
                yaxis_title="Frequency",
                height=300
            )
            st.plotly_chart(fig, use_container_width=True)
    
    if st.session_state.inventory_results is not None:
        st.markdown("---")
        st.subheader("Inventory Policy Details")
        
        results = st.session_state.inventory_results
        st.dataframe(results.head(20), use_container_width=True)
        
        # Risk pooling analysis
        if st.button("Analyze Risk Pooling Benefits"):
            with st.spinner("Analyzing risk pooling..."):
                pooling = st.session_state.inventory_optimizer.risk_pooling_analysis()
                
                st.subheader("Risk Pooling Analysis")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("CV Reduction", f"{pooling['cv_reduction_pct']:.1f}%")
                with col2:
                    st.metric("Safety Stock Reduction", 
                             f"{pooling['safety_stock_reduction_pct']:.1f}%")
                with col3:
                    st.metric("Annual Savings", f"${pooling['annual_cost_savings']:,.0f}")


def show_vehicle_routing():
    """Display vehicle routing page"""
    st.header(" Vehicle Routing Optimization (CVRPTW)")
    
    if st.session_state.data is None:
        st.warning(" Please generate data first in the Data Generation module.")
        return
    
    st.markdown("""
    Solve the Capacitated Vehicle Routing Problem with Time Windows using 
    Clarke-Wright Savings and Local Search algorithms.
    """)
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("Routing Settings")
        
        warehouse_id = st.selectbox(
            "Select Warehouse:",
            range(min(10, len(st.session_state.data['warehouses']))),
            format_func=lambda x: f"Warehouse {x}"
        )
        
        sample_size = st.slider("Number of Customers", 50, 500, 100, 50)
        
        if st.button(" Solve VRP", type="primary"):
            with st.spinner("Solving vehicle routing problem..."):
                solver = VRPSolver(st.session_state.data, warehouse_id=warehouse_id)
                routes = solver.solve(sample_size=sample_size)
                
                st.session_state.vrp_results = routes
                st.session_state.vrp_solver = solver
                
                st.success(f"Generated {len(routes)} routes!")
    
    with col2:
        if st.session_state.vrp_results is not None:
            st.subheader("Routing Results")
            
            metrics = st.session_state.vrp_solver.calculate_vrp_metrics()
            
            col_a, col_b, col_c, col_d = st.columns(4)
            
            with col_a:
                st.metric("Routes", metrics['num_routes'])
            with col_b:
                st.metric("Total Distance", f"{metrics['total_distance']:,.0f} mi")
            with col_c:
                st.metric("Avg Utilization", f"{metrics['avg_utilization_pct']:.1f}%")
            with col_d:
                st.metric("Total Cost", f"${metrics['total_cost']:,.0f}")
            
            # Route distance distribution
            st.subheader("Route Characteristics")
            
            routes_df = st.session_state.vrp_solver.get_route_dataframe()
            
            fig = make_subplots(
                rows=1, cols=2,
                subplot_titles=('Distance Distribution', 'Utilization Distribution')
            )
            
            fig.add_trace(
                go.Histogram(x=routes_df['distance'], nbinsx=20, name='Distance',
                           marker_color='#2E75B5'),
                row=1, col=1
            )
            
            fig.add_trace(
                go.Histogram(x=routes_df['utilization_pct'], nbinsx=20, name='Utilization',
                           marker_color='#5B9BD5'),
                row=1, col=2
            )
            
            fig.update_xaxes(title_text="Distance (miles)", row=1, col=1)
            fig.update_xaxes(title_text="Utilization (%)", row=1, col=2)
            fig.update_yaxes(title_text="Frequency", row=1, col=1)
            fig.update_layout(height=300, showlegend=False)
            
            st.plotly_chart(fig, use_container_width=True)
    
    if st.session_state.vrp_results is not None:
        st.markdown("---")
        st.subheader("Route Details")
        
        routes_df = st.session_state.vrp_solver.get_route_dataframe()
        st.dataframe(routes_df, use_container_width=True)


def show_monte_carlo():
    """Display Monte Carlo simulation page"""
    st.header(" Monte Carlo Simulation")
    
    if st.session_state.data is None:
        st.warning(" Please generate data first in the Data Generation module.")
        return
    
    st.markdown("""
    Evaluate supply chain performance under uncertainty using Monte Carlo simulation.
    Analyzes demand variability, transportation disruptions, and service level risks.
    """)
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("Simulation Settings")
        
        num_sims = st.select_slider(
            "Number of Simulations",
            options=[1000, 2000, 5000, 10000],
            value=5000
        )
        
        num_days = st.slider("Simulation Days", 90, 365, 365, 30)
        
        if st.button(" Run Simulation", type="primary"):
            with st.spinner(f"Running {num_sims:,} simulations..."):
                simulator = MonteCarloSimulator(st.session_state.data)
                results = simulator.run_simulation(
                    num_simulations=num_sims,
                    num_days=num_days,
                    verbose=False
                )
                
                st.session_state.simulation_results = results
                st.session_state.simulator = simulator
                
                st.success(" Simulation completed!")
    
    with col2:
        if st.session_state.simulation_results is not None:
            st.subheader("Simulation Results")
            
            results = st.session_state.simulation_results
            
            col_a, col_b = st.columns(2)
            
            with col_a:
                st.metric("Mean Fill Rate", f"{results['fill_rate_mean']*100:.2f}%",
                         delta=f"±{results['fill_rate_std']*100:.2f}%")
                st.metric("Mean Total Cost", f"${results['cost_mean']:,.0f}",
                         delta=f"±${results['cost_std']:,.0f}")
            
            with col_b:
                st.metric("95% CI Fill Rate", 
                         f"[{results['fill_rate_ci_lower']*100:.1f}%, {results['fill_rate_ci_upper']*100:.1f}%]")
                st.metric("95% CI Cost",
                         f"[${results['cost_ci_lower']:,.0f}, ${results['cost_ci_upper']:,.0f}]")
            
            # Distribution plots
            st.subheader("Distribution Analysis")
            
            fig = make_subplots(
                rows=1, cols=2,
                subplot_titles=('Fill Rate Distribution', 'Cost Distribution')
            )
            
            fig.add_trace(
                go.Histogram(x=np.array(results['fill_rates'])*100, nbinsx=50,
                           marker_color='#2E75B5', name='Fill Rate'),
                row=1, col=1
            )
            
            fig.add_trace(
                go.Histogram(x=results['total_costs'], nbinsx=50,
                           marker_color='#5B9BD5', name='Cost'),
                row=1, col=2
            )
            
            fig.update_xaxes(title_text="Fill Rate (%)", row=1, col=1)
            fig.update_xaxes(title_text="Total Cost ($)", row=1, col=2)
            fig.update_yaxes(title_text="Frequency", row=1, col=1)
            fig.update_layout(height=350, showlegend=False)
            
            st.plotly_chart(fig, use_container_width=True)
    
    if st.session_state.simulation_results is not None:
        st.markdown("---")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Cost Components")
            
            results = st.session_state.simulation_results
            
            components = pd.DataFrame({
                'Component': ['Transportation', 'Inventory', 'Disruptions'],
                'Mean Cost': [
                    results['transport_cost_mean'],
                    results['inventory_cost_mean'],
                    results['disruption_cost_mean']
                ]
            })
            
            fig = px.bar(components, x='Component', y='Mean Cost',
                        color='Component',
                        color_discrete_sequence=['#1F4E78', '#2E75B5', '#5B9BD5'])
            fig.update_layout(height=350, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.subheader("Risk Analysis")
            
            risk = st.session_state.simulator.risk_analysis()
            
            st.metric("VaR (95%)", f"${risk['var_95_pct']:,.0f}")
            st.metric("CVaR (95%)", f"${risk['cvar_95_pct']:,.0f}")
            st.metric("Prob. Exceed 120% Cost", f"{risk['prob_exceed_120pct_cost']*100:.2f}%")
            st.metric("Prob. Below Service Target", 
                     f"{risk['prob_below_service_target']*100:.2f}%")


def show_results_dashboard():
    """Display comprehensive results dashboard"""
    st.header(" Comprehensive Results Dashboard")
    
    if st.session_state.data is None:
        st.warning(" Please run the optimization modules first.")
        return
    
    st.markdown("### Overall Performance Summary")
    
    # Check which modules have been run
    modules_run = {
        'Network Design': st.session_state.network_results is not None,
        'Inventory Optimization': st.session_state.inventory_results is not None,
        'Vehicle Routing': st.session_state.vrp_results is not None,
        'Monte Carlo': st.session_state.simulation_results is not None
    }
    
    # Display module status
    col1, col2, col3, col4 = st.columns(4)
    for col, (module, status) in zip([col1, col2, col3, col4], modules_run.items()):
        with col:
            if status:
                st.success(f" {module}")
            else:
                st.info(f" {module}")
    
    st.markdown("---")
    
    # Comparison: Baseline vs Optimized
    if any(modules_run.values()):
        st.subheader("Before & After Comparison")
        
        # Create comparison dataframe
        comparison_data = {
            'Metric': ['Transport Cost (% Revenue)', 'Vehicle Utilization (%)', 
                      'Delivery SLA (%)', 'Inventory Cost (Index)'],
            'Baseline': [
                BASELINE_METRICS['transport_cost_pct_revenue'],
                BASELINE_METRICS['vehicle_utilization'],
                BASELINE_METRICS['delivery_sla_compliance'],
                BASELINE_METRICS['inventory_carrying_cost_pct']
            ],
            'Target': [
                TARGET_METRICS['transport_cost_pct_revenue'],
                TARGET_METRICS['vehicle_utilization'],
                TARGET_METRICS['delivery_sla_compliance'],
                TARGET_METRICS['inventory_carrying_cost_pct']
            ]
        }
        
        if st.session_state.network_results is not None:
            costs = st.session_state.network_optimizer.calculate_cost_breakdown()
            comparison_data['Optimized'] = [
                costs['transport_pct_revenue'],
                comparison_data['Target'][1],  # Placeholder
                comparison_data['Target'][2],  # Placeholder
                comparison_data['Target'][3]   # Placeholder
            ]
        
        df_comparison = pd.DataFrame(comparison_data)
        
        fig = go.Figure()
        
        fig.add_trace(go.Bar(
            name='Baseline',
            x=df_comparison['Metric'],
            y=df_comparison['Baseline'],
            marker_color='#C00000'
        ))
        
        fig.add_trace(go.Bar(
            name='Target',
            x=df_comparison['Metric'],
            y=df_comparison['Target'],
            marker_color='#2E75B5'
        ))
        
        if 'Optimized' in df_comparison.columns:
            fig.add_trace(go.Bar(
                name='Optimized',
                x=df_comparison['Metric'],
                y=df_comparison['Optimized'],
                marker_color='#00B050'
            ))
        
        fig.update_layout(
            barmode='group',
            height=400,
            xaxis_title="Metric",
            yaxis_title="Value"
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Detailed metrics by module
    tabs = st.tabs(["Network Design", "Inventory", "Routing", "Simulation"])
    
    with tabs[0]:
        if st.session_state.network_results is not None:
            results = st.session_state.network_results
            costs = st.session_state.network_optimizer.calculate_cost_breakdown()
            summary = st.session_state.network_optimizer.generate_summary_report()
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Warehouses Open", results['num_open_warehouses'])
            with col2:
                st.metric("Total Cost", f"${costs['total_cost']:,.0f}")
            with col3:
                st.metric("Avg Utilization", f"{summary['utilization_pct'].mean():.1f}%")
            
            st.dataframe(summary, use_container_width=True)
        else:
            st.info("Run Network Design optimization to see results")
    
    with tabs[1]:
        if st.session_state.inventory_results is not None:
            metrics = st.session_state.inventory_optimizer.calculate_inventory_metrics()
            results = st.session_state.inventory_results
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Inventory", f"${metrics['total_inventory_value']:,.0f}")
            with col2:
                st.metric("Holding Cost", f"${metrics['total_holding_cost']:,.0f}")
            with col3:
                st.metric("Turnover", f"{metrics['inventory_turnover']:.2f}x")
            with col4:
                st.metric("Fill Rate", f"{metrics['fill_rate_pct']:.1f}%")
            
            st.dataframe(results.head(20), use_container_width=True)
        else:
            st.info("Run Inventory Optimization to see results")
    
    with tabs[2]:
        if st.session_state.vrp_results is not None:
            metrics = st.session_state.vrp_solver.calculate_vrp_metrics()
            routes_df = st.session_state.vrp_solver.get_route_dataframe()
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Routes", metrics['num_routes'])
            with col2:
                st.metric("Total Distance", f"{metrics['total_distance']:,.0f} mi")
            with col3:
                st.metric("Avg Utilization", f"{metrics['avg_utilization_pct']:.1f}%")
            with col4:
                st.metric("Total Cost", f"${metrics['total_cost']:,.0f}")
            
            st.dataframe(routes_df, use_container_width=True)
        else:
            st.info("Run Vehicle Routing to see results")
    
    with tabs[3]:
        if st.session_state.simulation_results is not None:
            results = st.session_state.simulation_results
            risk = st.session_state.simulator.risk_analysis()
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Mean Fill Rate", f"{results['fill_rate_mean']*100:.2f}%")
            with col2:
                st.metric("Mean Cost", f"${results['cost_mean']:,.0f}")
            with col3:
                st.metric("VaR (95%)", f"${risk['var_95_pct']:,.0f}")
            with col4:
                st.metric("Cost Volatility", f"{risk['cost_volatility']:.4f}")
            
            # Create summary table
            summary_data = {
                'Metric': ['Fill Rate Mean', 'Fill Rate Std', 'Cost Mean', 'Cost Std',
                          'Stockouts Mean', 'VaR 95%', 'CVaR 95%'],
                'Value': [
                    f"{results['fill_rate_mean']*100:.2f}%",
                    f"{results['fill_rate_std']*100:.2f}%",
                    f"${results['cost_mean']:,.0f}",
                    f"${results['cost_std']:,.0f}",
                    f"{results['stockout_mean']:.0f}",
                    f"${risk['var_95_pct']:,.0f}",
                    f"${risk['cvar_95_pct']:,.0f}"
                ]
            }
            st.dataframe(pd.DataFrame(summary_data), use_container_width=True)
        else:
            st.info("Run Monte Carlo Simulation to see results")


if __name__ == "__main__":
    main()
