import streamlit as st
import pandas as pd
import requests
import os
import re
from google.cloud import bigquery
from PIL import Image
from io import BytesIO

# ✅ Set Google Cloud Credentials
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "bold-future-382720-c72bf32590fe.json"

# ✅ Initialize BigQuery client
project_id = "bold-future-382720"
client = bigquery.Client(project=project_id)

# ✅ Set Up Groq API Key (For Marketing Content)
GROQ_API_KEY = f"your api key"
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

# ✅ Function to Fetch Customer Data from BigQuery
def fetch_customer_data(product_category, customer_segment):
    query = f"""
        SELECT customer_id, product_category, category_segment, sentiment, extracted_keywords, review_body
        FROM `bold-future-382720.amazon_reviews_dataset.customer_product_campaign_data`
        WHERE product_category = '{product_category}' 
        AND category_segment LIKE '{customer_segment}%'
        ORDER BY RAND()
        LIMIT 5
    """
    return client.query(query).to_dataframe()

# ✅ Function to Generate AI Marketing Campaign
def generate_marketing_campaign(customer_id, product_category, category_segment, sentiment, keywords, review_body):
    """
    Uses AI to generate:
    - Subject line
    - Email content
    - Ad copy
    - Engaging poster image
    """
    extracted_keywords = eval(keywords) if isinstance(keywords, str) else keywords

    ai_prompt = f"""
    Generate a personalized marketing campaign for a {category_segment} customer interested in {product_category}.
    
    Customer ID: {customer_id}
    Sentiment: {sentiment}
    Keywords: {', '.join(extracted_keywords)}
    Customer Review: "{review_body}"

    **Output format:**
    SUBJECT: [Generated subject line]
    EMAIL: [Generated email content]
    AD: [Generated social media ad copy]
    """

    payload = {
        "model": "deepseek-r1-distill-llama-70b",
        "messages": [{"role": "user", "content": ai_prompt}],
        "max_tokens": 4096,
        "temperature": 0.6,
        "top_p": 0.95,
    }

    headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}

    try:
        response = requests.post(GROQ_API_URL, json=payload, headers=headers)
        response.raise_for_status()
        json_response = response.json()

        if "choices" in json_response and len(json_response["choices"]) > 0:
            generated_text = json_response["choices"][0].get("message", {}).get("content", "").strip()

            # ✅ Extracting Subject, Email, and Ad Copy Using Regex
            subject_match = re.search(r"SUBJECT:\s*(.+)", generated_text, re.IGNORECASE)
            email_match = re.search(r"EMAIL:\s*(.+?)\s*(?=\n[A-Z]+:|$)", generated_text, re.IGNORECASE | re.DOTALL)
            ad_match = re.search(r"AD:\s*(.+)", generated_text, re.IGNORECASE | re.DOTALL)

            subject_line = subject_match.group(1).strip() if subject_match else "⚠️ No Subject Generated"
            email_body = email_match.group(1).strip() if email_match else "⚠️ No Email Content Generated"
            ad_copy = ad_match.group(1).strip() if ad_match else "⚠️ No Ad Copy Generated"

            # ✅ Generate an Advertisement Poster
            poster_url = generate_ad_poster(product_category, ad_copy)

            return subject_line, email_body, ad_copy, poster_url
        else:
            return "⚠️ No content generated", "⚠️ No Email Content", "⚠️ No Ad Copy", None

    except requests.exceptions.RequestException as e:
        return f"❌ API Error: {str(e)}", "❌ API Error", "❌ API Error", None

# ✅ Function to Generate Advertisement Poster
def generate_ad_poster(product_category, ad_copy):
    """
    Generates a poster based on the product category and ad copy.
    Uses a free image generation API (DALL·E or any open-source alternative).
    """
    dalle_api_url = "https://api.openai.com/v1/images/generations"
    dalle_headers = {"Authorization": f"Bearer YOUR_DALLE_API_KEY", "Content-Type": "application/json"}
    dalle_payload = {
        "model": "dall-e-2",
        "prompt": f"Create a visually engaging advertisement poster for {product_category}. The text should be: '{ad_copy}'. Make it modern and attractive.",
        "size": "1024x1024"
    }

    try:
        response = requests.post(dalle_api_url, json=dalle_payload, headers=dalle_headers)
        response.raise_for_status()
        poster_url = response.json()["data"][0]["url"]
        return poster_url
    except requests.exceptions.RequestException:
        return None

# ✅ Streamlit UI
st.title("📊 AI-Driven Personalized Marketing Campaigns")
st.markdown("🚀 Fetch AI-generated marketing campaigns for different customer segments from **Google BigQuery**.")

# **Step 1: Select Product Category**
product_categories = ["Books", "Music", "Video DVD", "Digital Video Download", "Electronics"]
selected_product_category = st.selectbox("📌 Select a Product Category:", product_categories)

# **Step 2: Select Customer Segment**
customer_segments = ["At Risk", "Champion", "Hibernating", "Loyal Customers", "Potential Loyalist"]
selected_segment = st.radio("🎯 Select a Customer Segment:", customer_segments, horizontal=True)

# **Step 3: Fetch Customers**
if st.button("Fetch Customer Data"):
    df = fetch_customer_data(selected_product_category, selected_segment)
    st.dataframe(df)

    if not df.empty:
        selected_customer_id = st.selectbox("👤 Select a Customer:", df["customer_id"].astype(str))

        # **Step 4: Generate AI Marketing Campaign**
        if st.button("🎯 Generate Marketing Campaign"):
            customer_row = df[df["customer_id"].astype(str) == selected_customer_id].iloc[0]
            subject, email, ad_copy, poster_url = generate_marketing_campaign(
                customer_row["customer_id"],
                customer_row["product_category"],
                customer_row["category_segment"],
                customer_row["sentiment"],
                customer_row["extracted_keywords"],
                customer_row["review_body"]
            )

            # **Step 5: Display AI-Generated Marketing Content**
            st.markdown("## 📌 AI-Generated Marketing Campaign")

            # Subject Line
            st.subheader("📢 Subject Line:")
            st.write(subject)

            # Email Body
            st.subheader("📧 Email Content:")
            st.markdown(email)

            # Ad Copy
            st.subheader("📝 Ad Copy:")
            st.markdown(ad_copy)

            # Display Generated Advertisement Poster
            if poster_url:
                st.subheader("🎨 Advertisement Poster:")
                image = Image.open(BytesIO(requests.get(poster_url).content))
                st.image(image, use_column_width=True)
            else:
                st.warning("⚠️ No poster generated.")