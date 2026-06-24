import os
import json
import streamlit as st
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from typing import List

# ==========================================
# 1. DEFINE THE DATA STRUCTURE (Pydantic)
# ==========================================
class ItineraryItem(BaseModel):
    time: str = Field(description="Suggested time, e.g., '2:00 PM'")
    venue: str = Field(description="Name of the venue or location")
    activity: str = Field(description="Short description of what to do there")

class ItineraryPath(BaseModel):
    path_type: str = Field(description="Path A (High-Efficiency), Path B (Low-Stress), or Path C (Budget Saver)")
    title: str = Field(description="Catchy name for this specific plan option")
    items: List[ItineraryItem]
    estimated_cost: str = Field(description="Estimated cost per person, e.g., '₹800/person'")
    travel_summary: str = Field(description="Brief summary of travel/transit between spots")

class PlanDumpResponse(BaseModel):
    paths: List[ItineraryPath] = Field(description="Exactly three distinct itinerary options")

# ==========================================
# 2. STREAMLIT UI SETUP
# ==========================================
st.set_page_config(page_title="PlanDump AI Prototype", page_icon="☾", layout="centered")

st.title("PlanDump AI ☾")
st.caption("Convert fragmented group chat chaos into 3 ready-to-share itineraries.")

# Input Area
user_input = st.text_area(
    "Paste the chaos here:", 
    placeholder="Example:\n- Priya: let's do something Saturday\n- Rohan: [link to New Rooftop Cafe]\n- Aisha: Let's get ramen at Daikoku\n- Maybe bowling later at SMAAAASH?",
    height=150
)

# Optional image upload for screenshots
uploaded_file = st.file_uploader("Optional: Upload a chat screenshot or menu", type=["png", "jpg", "jpeg"])

# Sidebar for API Key to keep it clean
st.sidebar.title("Configuration 🔑")
api_key = st.sidebar.text_input("Enter Gemini API Key", type="password")

if st.sidebar.button("Reset App"):
    st.rerun()

# Execution Logic
if st.button("Dump & Plan ✨", type="primary"):
    if not api_key:
        st.error("Please add your Gemini API Key in the left sidebar to proceed.")
        st.stop()
        
    if not user_input and not uploaded_file:
        st.warning("Please provide some text or an image input.")
        st.stop()
        
    with st.spinner("Synthesizing chaos into concrete plans..."):
        try:
            # Initialize the official Gemini Client
            client = genai.Client(api_key=api_key)
            
            # Prepare contents for the API call
            contents = []
            
            # System prompt to enforce your product decisions
            system_instruction = """
            You are PlanDump AI, an elite coordination engine for Gen Z friend groups. 
            Analyze the provided unstructured inputs (chat scraps, links, place names, or screenshots).
            
            Generate EXACTLY three distinct itineraries structured around the user's intent:
            - Path A (High-Efficiency): Sequenced to minimize travel time/traffic.
            - Path B (Low-Stress): Wide time buffers, fewer transitions, casual.
            - Path C (Budget Saver): Lower cost options, walkable corridors, or public transit.
            
            Assume the current location context is a major Indian metro (like Bangalore, Mumbai, or Delhi) unless specified otherwise. Make realistic assumptions about travel times and costs in INR (₹).
            """
            
            if user_input:
                contents.append(user_input)
            if uploaded_file:
                # Read image bytes for Gemini
                image_bytes = uploaded_file.read()
                contents.append(types.Part.from_bytes(data=image_bytes, mime_type=uploaded_file.type))
            
            # Request Structured Output from Gemini 2.5 Flash
            response = client.models.generate_content(
                model='gemini-3.1-flash-lite',
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    response_schema=PlanDumpResponse,
                    temperature=0.4
                ),
            )
            
            # Parse the JSON response
            result_json = json.loads(response.text)
            
            st.success("Plans Generated! Pick an option below:")
            st.divider()
            
            # ==========================================
            # 3. RENDER THE OUTPUT ITINERARIES
            # ==========================================
            for path in result_json.get("paths", []):
                with st.expander(f"📌 {path['path_type']}: {path['title']}", expanded=True):
                    
                    # Display the steps
                    for item in path['items']:
                        st.markdown(f"**⏱️ {item['time']}** — *{item['venue']}*")
                        st.caption(item['activity'])
                    
                    st.markdown(f"**Cost:** {path['estimated_cost']} | **Transit:** {path['travel_summary']}")
                    
                    # Format text for easy WhatsApp copying
                    whatsapp_text = f"🚨 *{path['path_type'].upper()}: {path['title']}* 🚨\n\n"
                    for item in path['items']:
                        whatsapp_text += f"• {item['time']} - {item['venue']}\n"
                    whatsapp_text += f"\n💰 {path['estimated_cost']}\n🚗 {path['travel_summary']}"
                    
                    # Copy Button
                    st.code(whatsapp_text, language="text")
                    
        except Exception as e:
            st.error(f"An error occurred during processing: {e}")