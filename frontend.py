import streamlit as st
import requests
import re

# 1. Page Setup
st.set_page_config(page_title="Product Insights AI", page_icon="✨", layout="centered")
st.title("✨ Product Review Insights")
st.write("Select a product to instantly extract AI-driven pros, cons, and sentiment.")

# ---------------------------------------------------------
# 2. Dynamic Dropdown (Fetching from FastAPI)
# ---------------------------------------------------------
try:
    # Fetch available products from your backend
    res = requests.get("http://127.0.0.1:8000/products")
    res.raise_for_status()
    product_data = res.json().get("top_products", [])
    
    # Format options for the dropdown: "B0863TXGM3 (1245 reviews)"
    options = [f"{p['product_id']} ({p['total_reviews']} reviews)" for p in product_data]
except Exception as e:
    st.warning("⚠️ Could not connect to backend to fetch products. Is FastAPI running?")
    options = []

# Streamlit Selectbox replaces the old text_input
selected_option = st.selectbox("Select Product ID:", options=options, index=0 if options else None)

# ---------------------------------------------------------
# 3. The Analyze Button
# ---------------------------------------------------------
if st.button("Analyze Reviews", type="primary"):
    if not selected_option:
        st.warning("⚠️ Please select a Product ID.")
    else:
        # Extract just the ID string (e.g., "B0863TXGM3") from the dropdown selection
        product_id = selected_option.split(" ")[0]

        with st.spinner("AI is reading reviews and extracting evidence..."):
            try:
                # Call the FastAPI Backend
                api_url = f"http://127.0.0.1:8000/insights/{product_id}"
                response = requests.post(api_url)
                
                # If the API finds the product (200 OK)
                if response.status_code == 200:
                    data = response.json()
                    
                    # --- DISPLAY SUMMARY ---
                    st.subheader("📊 AI Summary")
                    st.info(data['summary'])
                    st.metric(label="AI Confidence Level", value=data['confidence'].upper())
                    
                    st.divider()

                    # --- AGGREGATE & DISPLAY ASPECTS (V0 Style) ---
                    st.subheader("🔍 Top Aspects")
                    
                    # Step 1: Group duplicates and calculate average percentages
                    unique_aspects = {}
                    for item in data.get('top_aspects', []):
                        name = item.get('aspect', 'Feature').lower()
                        
                        # Clean up the score safely (handles strings, decimals, and whole numbers)
                        raw_score = item.get('score', 0.85)
                        if isinstance(raw_score, str):
                            raw_score = float(re.sub(r'[^0-9.]', '', raw_score)) or 85.0
                        score_float = raw_score if raw_score <= 1.0 else raw_score / 100.0
                        
                        if name not in unique_aspects:
                            unique_aspects[name] = {'total_score': 0.0, 'mentions': 0}
                            
                        unique_aspects[name]['total_score'] += score_float
                        unique_aspects[name]['mentions'] += item.get('reviewCount', 1)

                    # Step 2: Render them in a 2-column grid using Custom HTML to match React V0
                    cols = st.columns(2)
                    col_idx = 0
                    
                    for aspect_name, stats in unique_aspects.items():
                        avg_score_float = stats['total_score'] / stats['mentions']
                        score_pct = min(100, max(0, int(avg_score_float * 100))) # Ensure between 0-100
                        
                        # Draw the custom V0-style card
                        with cols[col_idx % 2]:
                            st.markdown(f"""
                            <div style="background-color: #111827; padding: 15px; border-radius: 10px; border: 1px solid #1e293b; margin-bottom: 15px;">
                                <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                                    <strong style="color: #f1f5f9; font-family: monospace; text-transform: capitalize;">{aspect_name}</strong>
                                    <span style="color: #3b82f6; font-weight: bold; font-family: monospace;">{score_pct}%</span>
                                </div>
                                <div style="background-color: #1e293b; border-radius: 5px; height: 6px; width: 100%; margin-bottom: 8px;">
                                    <div style="background-color: #3b82f6; width: {score_pct}%; height: 100%; border-radius: 5px;"></div>
                                </div>
                                <div style="color: #64748b; font-size: 12px; font-family: monospace;">{stats['mentions']} mentions</div>
                            </div>
                            """, unsafe_allow_html=True)
                        col_idx += 1

                    st.divider()
                    
                    # --- DISPLAY PROS & CONS ---
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.success("✅ Top Pros")
                        if not data.get('pros'):
                            st.write("No major pros found.")
                        for pro in data.get('pros', []):
                            st.markdown(f"**{pro.get('text', '')}**")
                            st.caption(f"📝 Evidence: *\"{pro.get('evidence', '')}\"*")
                            
                    with col2:
                        st.error("❌ Top Cons")
                        if not data.get('cons'):
                            st.write("No major cons found.")
                        for con in data.get('cons', []):
                            st.markdown(f"**{con.get('text', '')}**")
                            st.caption(f"📝 Evidence: *\"{con.get('evidence', '')}\"*")
                            
                # --- GRACEFUL ERROR HANDLING ---
                elif response.status_code == 404:
                    st.warning(f"Product '{product_id}' not found in the dataset.")
                else:
                    st.error("Something went wrong on the server.")
                    
            except requests.exceptions.ConnectionError:
                st.error("🚨 Could not connect to the Backend API. Make sure FastAPI is running!")