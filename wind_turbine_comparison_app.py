import streamlit as st
import numpy as np
import math
import matplotlib.pyplot as plt

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="Wind Turbine AEP Comparison Tool", layout="wide")
st.title("Wind Turbine AEP Comparison Tool")
st.markdown("Compare the Annual Energy Production (AEP) of two different wind turbines operating in the same wind climate. Adjust the site conditions and turbine specifications in the sidebar.")

# --- SIDEBAR INPUTS ---
st.sidebar.header("🌍 Site Wind Conditions")
v_meas = st.sidebar.number_input("Avg Wind Speed at measurement height (m/s)", min_value=3.0, max_value=15.0, value=6.5, step=0.1)
h_meas = st.sidebar.number_input("Measurement Height (m)", min_value=1.0, max_value=200.0, value=10.0, step=1.0)
z0 = st.sidebar.number_input("Terrain Roughness Length z0 (m)", min_value=0.0001, max_value=3.0, value=0.1, step=0.01, format="%.4f")
k = st.sidebar.slider("Weibull Shape Parameter (k)", min_value=1.2, max_value=3.5, value=2.0, step=0.1)
rho = st.sidebar.number_input("Air Density (kg/m³)", min_value=0.9, max_value=1.5, value=1.225, step=0.01)

st.sidebar.markdown("---")
st.sidebar.header("🌬️ Turbine 1 Specifications")
t1_prated = st.sidebar.number_input("Rated Power (kW)", min_value=100, max_value=20000, value=2000, step=100, key="t1_prated")
t1_d = st.sidebar.number_input("Rotor Diameter (m)", min_value=10, max_value=300, value=90, step=1, key="t1_d")
t1_cp = st.sidebar.slider("Aerodynamic Power Coefficient (Cp)", min_value=0.20, max_value=0.59, value=0.45, step=0.01, key="t1_cp")
t1_h = st.sidebar.number_input("Hub Height (m)", min_value=20, max_value=250, value=80, step=1, key="t1_h")
t1_vout = st.sidebar.number_input("Cut-out Wind Speed (m/s)", min_value=15.0, max_value=35.0, value=25.0, step=0.5, key="t1_vout")
t1_eff = st.sidebar.slider("Drivetrain Efficiency", min_value=0.80, max_value=1.00, value=0.95, step=0.01, key="t1_eff")

st.sidebar.markdown("---")
st.sidebar.header("🌬️ Turbine 2 Specifications")
t2_prated = st.sidebar.number_input("Rated Power (kW)", min_value=100, max_value=20000, value=3000, step=100, key="t2_prated")
t2_d = st.sidebar.number_input("Rotor Diameter (m)", min_value=10, max_value=300, value=112, step=1, key="t2_d")
t2_cp = st.sidebar.slider("Aerodynamic Power Coefficient (Cp)", min_value=0.20, max_value=0.59, value=0.47, step=0.01, key="t2_cp")
t2_h = st.sidebar.number_input("Hub Height (m)", min_value=20, max_value=250, value=100, step=1, key="t2_h")
t2_vout = st.sidebar.number_input("Cut-out Wind Speed (m/s)", min_value=15.0, max_value=35.0, value=25.0, step=0.5, key="t2_vout")
t2_eff = st.sidebar.slider("Drivetrain Efficiency", min_value=0.80, max_value=1.00, value=0.94, step=0.01, key="t2_eff")

# Assume a standard cut-in wind speed for both
v_in = 3.0 

# --- CALCULATION ENGINE ---
def calculate_turbine_performance(v_meas, h_meas, z0, k, rho, P_rated_kw, D, Cp, H, v_out, eta_dt, v_in=3.0):
    # 1. Extrapolate wind speed to hub height using logarithmic wind shear profile
    v_H = v_meas * (math.log(H / z0) / math.log(h_meas / z0))
    
    # 2. Calculate Weibull scale parameter (c) at hub height
    # Using math.gamma which is part of the standard Python math library
    c = v_H / math.gamma(1 + 1/k)
    
    A = math.pi * (D / 2)**2
    P_rated_w = P_rated_kw * 1000
    
    # Arrays for analysis (0 to 35 m/s in 0.1 m/s increments)
    v_arr = np.linspace(0, 35, 351)
    power_arr = np.zeros_like(v_arr)
    energy_arr = np.zeros_like(v_arr)
    
    for i, v in enumerate(v_arr):
        # Calculate Weibull Probability Density
        if v > 0:
            pdf = (k / c) * ((v / c)**(k - 1)) * math.exp(-((v / c)**k))
        else:
            pdf = 0.0
            
        # Calculate Power Output
        if v_in <= v < v_out:
            P_aero = 0.5 * rho * A * Cp * eta_dt * (v**3)
            P_output = min(P_aero, P_rated_w)
        else:
            P_output = 0.0
            
        power_arr[i] = P_output / 1000  # Convert to kW
        
        # Calculate Energy Yield Contribution (AEP as function of wind speed)
        # Power (kW) * Probability Density * 8760 hours / 1000 = MWh
        energy_arr[i] = (P_output / 1000) * pdf * 8760
        
    # Total AEP is the area under the energy distribution curve
    total_aep = np.trapz(energy_arr, v_arr)
    capacity_factor = (total_aep * 1000) / (P_rated_kw * 8760) * 100
    
    return {
        "v_H": v_H,
        "AEP": total_aep,
        "CF": capacity_factor,
        "v_arr": v_arr,
        "power_arr": power_arr,
        "energy_arr": energy_arr
    }

# Run calculations for both turbines
t1_results = calculate_turbine_performance(v_meas, h_meas, z0, k, rho, t1_prated, t1_d, t1_cp, t1_h, t1_vout, t1_eff)
t2_results = calculate_turbine_performance(v_meas, h_meas, z0, k, rho, t2_prated, t2_d, t2_cp, t2_h, t2_vout, t2_eff)

# --- DISPLAY METRICS ---
st.subheader("📊 Key Performance Metrics")
col1, col2, col3 = st.columns(3)

# Display metrics with Delta values showing Turbine 2 vs Turbine 1
with col1:
    st.metric("AEP (Turbine 1)", f"{t1_results['AEP']:,.1f} MWh/yr")
    st.metric("AEP (Turbine 2)", f"{t2_results['AEP']:,.1f} MWh/yr", delta=f"{t2_results['AEP'] - t1_results['AEP']:,.1f} MWh/yr")

with col2:
    st.metric("Capacity Factor (Turbine 1)", f"{t1_results['CF']:.1f} %")
    st.metric("Capacity Factor (Turbine 2)", f"{t2_results['CF']:.1f} %", delta=f"{t2_results['CF'] - t1_results['CF']:.1f} %")

with col3:
    st.metric("Hub Height Wind Speed (T1)", f"{t1_results['v_H']:.2f} m/s")
    st.metric("Hub Height Wind Speed (T2)", f"{t2_results['v_H']:.2f} m/s", delta=f"{t2_results['v_H'] - t1_results['v_H']:.2f} m/s")

st.markdown("---")

# --- PLOTTING ---
st.subheader("📈 Visual Comparison")
plot_col1, plot_col2 = st.columns(2)

# Plot 1: Power Curves
with plot_col1:
    fig1, ax1 = plt.subplots(figsize=(8, 5))
    ax1.plot(t1_results['v_arr'], t1_results['power_arr'], label=f"Turbine 1 ({t1_prated} kW)", color="#1f77b4", linewidth=2.5)
    ax1.plot(t2_results['v_arr'], t2_results['power_arr'], label=f"Turbine 2 ({t2_prated} kW)", color="#ff7f0e", linewidth=2.5, linestyle="--")
    
    ax1.set_title("Power Curve Comparison", fontsize=14, fontweight='bold')
    ax1.set_xlabel("Wind Speed (m/s)", fontsize=12)
    ax1.set_ylabel("Electrical Power Output (kW)", fontsize=12)
    ax1.set_xlim(0, 30)
    ax1.grid(True, linestyle='--', alpha=0.6)
    ax1.legend()
    st.pyplot(fig1)

# Plot 2: AEP as a function of wind speed
with plot_col2:
    fig2, ax2 = plt.subplots(figsize=(8, 5))
    ax2.fill_between(t1_results['v_arr'], t1_results['energy_arr'], alpha=0.4, color="#1f77b4", label=f"Turbine 1 Yield")
    ax2.fill_between(t2_results['v_arr'], t2_results['energy_arr'], alpha=0.4, color="#ff7f0e", label=f"Turbine 2 Yield")
    
    ax2.plot(t1_results['v_arr'], t1_results['energy_arr'], color="#1f77b4", linewidth=1.5)
    ax2.plot(t2_results['v_arr'], t2_results['energy_arr'], color="#ff7f0e", linewidth=1.5)
    
    ax2.set_title("AEP Distribution by Wind Speed", fontsize=14, fontweight='bold')
    ax2.set_xlabel("Wind Speed (m/s)", fontsize=12)
    ax2.set_ylabel("Energy Production Density (MWh / yr per m/s)", fontsize=12)
    ax2.set_xlim(0, 30)
    ax2.grid(True, linestyle='--', alpha=0.6)
    ax2.legend()
    st.pyplot(fig2)