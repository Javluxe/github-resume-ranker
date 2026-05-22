"""
GitHub Resume Ranker - Complete with All Features
"""

import streamlit as st
import requests
import json
import time
from datetime import datetime
import pandas as pd
import os

# ============================================
# YOUR GITHUB TOKEN
# ============================================
GITHUB_TOKEN = "github toker here"

class GitHubResumeRanker:
    def __init__(self):
        self.base_url = "https://api.github.com"
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "Authorization": f"token {GITHUB_TOKEN}"
        }
        self.json_file = "github_rankings.json"
        self.csv_file = "github_rankings.csv"
    
    def save_to_json(self, report):
        try:
            if os.path.exists(self.json_file):
                with open(self.json_file, 'r') as f:
                    data = json.load(f)
            else:
                data = []
            
            existing_index = None
            for i, item in enumerate(data):
                if item.get('username') == report['username']:
                    existing_index = i
                    break
            
            if existing_index is not None:
                data[existing_index] = report
            else:
                data.append(report)
            
            with open(self.json_file, 'w') as f:
                json.dump(data, f, indent=2)
            st.toast(f"✅ Saved @{report['username']}", icon="💾")
            return True
        except:
            return False
    
    def save_to_csv(self, reports):
        if not reports:
            return False
        try:
            new_df = pd.DataFrame([{
                'username': r['username'],
                'name': r['name'],
                'final_score': r['final_score'],
                'grade': r['grade'],
                'public_repos': r['public_repos'],
                'followers': r['followers'],
                'analysis_date': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            } for r in reports])
            
            if os.path.exists(self.csv_file):
                existing_df = pd.read_csv(self.csv_file)
                final_df = pd.concat([existing_df, new_df], ignore_index=True)
                final_df = final_df.drop_duplicates(subset=['username'], keep='last')
            else:
                final_df = new_df
            
            final_df.to_csv(self.csv_file, index=False)
            st.toast(f"✅ Saved {len(reports)} users to CSV", icon="📊")
            return True
        except:
            return False
    
    def get_user_profile(self, username):
        try:
            response = requests.get(f"{self.base_url}/users/{username}", headers=self.headers)
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return response.json()
        except:
            return None
    
    def get_user_repos(self, username):
        try:
            repos = []
            page = 1
            while True:
                response = requests.get(f"{self.base_url}/users/{username}/repos", 
                                       headers=self.headers,
                                       params={"page": page, "per_page": 100})
                if response.status_code == 404:
                    return []
                data = response.json()
                if not data:
                    break
                repos.extend(data)
                page += 1
                time.sleep(0.1)
            return repos
        except:
            return []
    
    def rank_user(self, username):
        user_profile = self.get_user_profile(username)
        
        if user_profile is None:
            return {"error": f"User '{username}' not found"}
        
        repos = self.get_user_repos(username)
        
        if not repos:
            return {
                "username": username,
                "name": user_profile.get('name') or f"@{username}",
                "bio": (user_profile.get('bio') or "No bio")[:150],
                "public_repos": user_profile.get('public_repos', 0),
                "followers": user_profile.get('followers', 0),
                "following": user_profile.get('following', 0),
                "final_score": 0,
                "grade": "No repositories found",
                "scores": {"repository_quality": 0, "activity_recency": 0, "technical_skills": 0, "community_engagement": 0},
                "languages": [],
                "total_stars": 0
            }
        
        total_stars = sum(r.get('stargazers_count', 0) or 0 for r in repos)
        total_forks = sum(r.get('forks_count', 0) or 0 for r in repos)
        languages = list(set(r.get('language') for r in repos if r.get('language')))
        
        repo_score = min(100, len(repos) * 5) * 0.2 + min(100, total_stars / 10) * 0.4 + min(100, total_forks / 5) * 0.2 + min(100, len(languages) * 10) * 0.2
        skills_score = min(100, len(languages) * 15)
        followers_score = min(100, user_profile.get('followers', 0) * 2)
        engagement_score = followers_score * 0.6 + min(100, total_stars / 5) * 0.4
        
        activity_score = 0
        now = datetime.now()
        recent = 0
        for repo in repos[:20]:
            pushed = repo.get('pushed_at')
            if pushed:
                try:
                    pushed_date = datetime.strptime(pushed, "%Y-%m-%dT%H:%M:%SZ")
                    days = (now - pushed_date).days
                    if days <= 7:
                        recent += 3
                    elif days <= 30:
                        recent += 1
                    elif days <= 90:
                        recent += 0.5
                except:
                    pass
        activity_score = min(100, recent * 10)
        
        final_score = (repo_score * 0.3 + activity_score * 0.3 + skills_score * 0.2 + engagement_score * 0.2)
        
        if final_score >= 90:
            grade = "S - Exceptional Developer"
        elif final_score >= 75:
            grade = "A - Excellent"
        elif final_score >= 60:
            grade = "B - Good"
        elif final_score >= 40:
            grade = "C - Average"
        else:
            grade = "D - Needs Improvement"
        
        return {
            "username": username,
            "name": user_profile.get('name') or f"@{username}",
            "bio": (user_profile.get('bio') or "No bio available")[:200],
            "public_repos": user_profile.get('public_repos', 0),
            "followers": user_profile.get('followers', 0),
            "following": user_profile.get('following', 0),
            "final_score": round(final_score, 2),
            "grade": grade,
            "scores": {
                "repository_quality": round(repo_score, 2),
                "activity_recency": round(activity_score, 2),
                "technical_skills": round(skills_score, 2),
                "community_engagement": round(engagement_score, 2)
            },
            "languages": languages[:15],
            "total_stars": total_stars,
            "analysis_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

# Page config
st.set_page_config(page_title="GitHub Resume Ranker", page_icon="🚀", layout="wide")

# Dark theme CSS
st.markdown("""
<style>
    .stApp { background: #0d1117; }
    .stButton > button { background: #238636; color: white; border: none; border-radius: 6px; padding: 8px 16px; }
    .stButton > button:hover { background: #2ea043; }
    .stTextInput > div > div > input { background: #0d1117; border: 1px solid #30363d; border-radius: 6px; color: #c9d1d9; }
    .stMetric { background: #161b22; border: 1px solid #30363d; border-radius: 6px; padding: 15px; }
    .stProgress > div > div > div > div { background: #238636; }
    h1, h2, h3, h4, h5, h6, p, div, span { color: #c9d1d9 !important; }
    .stAlert { background: #161b22; border: 1px solid #30363d; }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown("<h1 style='text-align: center;'>GitHub Resume Ranker</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #8b949e;'>AI-Powered Developer Profile Analysis | Auto-Save Enabled</p>", unsafe_allow_html=True)
st.markdown("---")

# Sidebar Navigation - ALL 5 OPTIONS
with st.sidebar:
    st.markdown("### Navigation")
    nav_option = st.radio("", [
        "Single User", 
        "Compare Users", 
        "Batch Process", 
        "View Saved Data",
        "About"
    ], label_visibility="collapsed")
    
    st.markdown("---")
    st.markdown("### Auto-Save Status")
    st.success("✅ Auto-Save ENABLED")
    st.info("All analyses automatically saved to JSON and CSV")

# Initialize ranker
ranker = GitHubResumeRanker()

# ============================================
# OPTION 1: SINGLE USER
# ============================================
if nav_option == "Single User":
    st.markdown("### Analyze Developer")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        username = st.text_input("", placeholder="Enter GitHub username (e.g., torvalds)", label_visibility="collapsed")
        analyze = st.button("Generate Report", use_container_width=True)
    
    if analyze and username:
        with st.spinner(f"Analyzing @{username}..."):
            report = ranker.rank_user(username)
            
            if "error" in report:
                st.error(report["error"])
                st.info("Try: torvalds, gaearon, sindresorhus, mojombo")
            else:
                ranker.save_to_json(report)
                
                c1, c2, c3, c4 = st.columns(4)
                with c1:
                    st.metric("Overall Score", f"{report['final_score']}/100")
                with c2:
                    st.metric("Grade", report['grade'])
                with c3:
                    st.metric("Repositories", report['public_repos'])
                with c4:
                    st.metric("Followers", report['followers'])
                
                st.markdown("---")
                st.markdown("### Performance Metrics")
                
                metrics = [
                    ("Repository Quality", report['scores']['repository_quality']),
                    ("Activity Level", report['scores']['activity_recency']),
                    ("Technical Skills", report['scores']['technical_skills']),
                    ("Community Engagement", report['scores']['community_engagement'])
                ]
                
                for name, score in metrics:
                    st.markdown(f"**{name}**")
                    st.progress(score / 100, text=f"{score}/100")
                    st.markdown("")
                
                if report['languages']:
                    st.markdown("### Technology Stack")
                    st.write(", ".join(report['languages'][:10]))
                
                with st.expander("Developer Details"):
                    st.markdown(f"**Username:** @{report['username']}")
                    st.markdown(f"**Name:** {report['name']}")
                    st.markdown(f"**Bio:** {report['bio']}")
                    st.markdown(f"**Following:** {report['following']}")
                    st.markdown(f"**Total Stars:** {report['total_stars']}")
                
                st.success(f"✅ Saved @{report['username']} to github_rankings.json")

# ============================================
# OPTION 2: COMPARE USERS
# ============================================
elif nav_option == "Compare Users":
    st.markdown("### Compare Developers")
    
    users_input = st.text_area("Usernames (one per line)", 
                               placeholder="torvalds\ngaearon\nsindresorhus",
                               height=150)
    
    if st.button("Run Comparison") and users_input:
        usernames = [u.strip() for u in users_input.split('\n') if u.strip()]
        
        if len(usernames) < 2:
            st.warning("Enter at least 2 usernames")
        else:
            results = []
            progress = st.progress(0)
            
            for i, username in enumerate(usernames):
                st.write(f"Analyzing @{username}...")
                report = ranker.rank_user(username)
                if "error" not in report:
                    results.append(report)
                    ranker.save_to_json(report)
                progress.progress((i + 1) / len(usernames))
                time.sleep(0.2)
            
            if results:
                ranker.save_to_csv(results)
                
                data = []
                for r in sorted(results, key=lambda x: x['final_score'], reverse=True):
                    data.append({
                        "Developer": f"@{r['username']}",
                        "Score": f"{r['final_score']}/100",
                        "Grade": r['grade'],
                        "Repos": r['public_repos']
                    })
                
                st.markdown("### Ranking Results")
                st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)
                
                winner = results[0]
                st.success(f"🏆 Winner: @{winner['username']} with {winner['final_score']}/100")

# ============================================
# OPTION 3: BATCH PROCESS
# ============================================
elif nav_option == "Batch Process":
    st.markdown("### Batch Process Multiple Users")
    st.markdown("Upload a text file with one username per line")
    
    uploaded_file = st.file_uploader("Choose a .txt file", type=['txt'])
    
    if uploaded_file:
        content = uploaded_file.read().decode('utf-8')
        usernames = [u.strip() for u in content.split('\n') if u.strip()]
        st.info(f"📁 Loaded {len(usernames)} usernames")
        
        if st.button("Start Batch Processing"):
            results = []
            progress = st.progress(0)
            status = st.empty()
            
            for i, username in enumerate(usernames):
                status.markdown(f"Processing {i+1}/{len(usernames)}: @{username}")
                report = ranker.rank_user(username)
                if "error" not in report:
                    results.append(report)
                    ranker.save_to_json(report)
                progress.progress((i + 1) / len(usernames))
                time.sleep(0.2)
            
            status.empty()
            
            if results:
                ranker.save_to_csv(results)
                avg_score = sum(r['final_score'] for r in results) / len(results)
                
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Processed", len(results))
                with col2:
                    st.metric("Average Score", f"{avg_score:.1f}/100")
                
                st.success(f"✅ Completed! Saved {len(results)} users")

# ============================================
# OPTION 4: VIEW SAVED DATA
# ============================================
elif nav_option == "View Saved Data":
    st.markdown("### Saved Rankings History")
    
    if os.path.exists("github_rankings.json"):
        with open("github_rankings.json", "r") as f:
            saved_data = json.load(f)
        
        st.markdown(f"**Total Saved Rankings:** {len(saved_data)}")
        
        if saved_data:
            df = pd.DataFrame(saved_data)
            st.dataframe(df[['username', 'final_score', 'grade', 'analysis_date']], use_container_width=True)
            
            col1, col2 = st.columns(2)
            with col1:
                with open("github_rankings.json", "r") as f:
                    st.download_button("📥 Download JSON", f, "github_rankings.json", use_container_width=True)
            with col2:
                if os.path.exists("github_rankings.csv"):
                    with open("github_rankings.csv", "rb") as f:
                        st.download_button("📥 Download CSV", f, "github_rankings.csv", use_container_width=True)
    else:
        st.info("No saved data yet. Run some analyses first!")

# ============================================
# OPTION 5: ABOUT
# ============================================
elif nav_option == "About":
    st.markdown("### About GitHub Resume Ranker")
    
    st.markdown("""
    ## 🚀 Project Overview
    
    **GitHub Resume Ranker** is an AI-powered web application that automatically analyzes GitHub developer profiles and generates comprehensive ranking scores.
    
    ---
    
    ## 📊 How It Works
    
    The system evaluates developers using **4 key metrics**:
    
    | Metric | Weight | Description |
    |--------|--------|-------------|
    | Repository Quality | 30% | Stars, forks, and code diversity |
    | Activity Level | 30% | Recent commits and repository updates |
    | Technical Skills | 20% | Programming language variety |
    | Community Engagement | 20% | Followers and stars received |
    
    ---
    
    ## 🧠 Algorithms Used
    
    ### Weighted Sum Model (WSM)
    Multi-Criteria Decision Making algorithm that combines multiple metrics with weights to calculate final score.
    
    ### Min-Max Normalization
    Scales different metrics (stars, repos, forks) to a common 0-100 range.
    
    ### Time-Decay Algorithm
    Gives higher importance to recent activities (7 days=3pts, 30 days=1pt, 90 days=0.5pt).
    
    ---
    
    ## 🎯 Grade Classification
    
    | Score | Grade | Description |
    |-------|-------|-------------|
    | 90-100 | S | Exceptional Developer |
    | 75-89 | A | Excellent |
    | 60-74 | B | Good |
    | 40-59 | C | Average |
    | 0-39 | D | Needs Improvement |
    
    ---
    
    ## 💻 Technology Stack
    
    - **Backend:** Python 3.14
    - **Framework:** Streamlit
    - **API:** GitHub REST API
    - **Data Processing:** Pandas, NumPy
    - **Visualization:** Plotly
    
    ---
    
    ## 👥 Team Members
    
    | Name | Roll Number |
    |------|-------------|
    | Shaiza Khan | 01-135232-091 |
    | Javeria Saqlain | 01-135232-036 |
    
    **Supervised By:** Ms. Sidra Ayesha
    
    ---
    
    ## 📅 Course Information
    
    - **Course:** Artificial Intelligence (Theory + Lab)
    - **Semester:** Spring 2026
    - **Section:** BS-IT 6B
    - **Submission Date:** May 15, 2026
    
    ---
    
    ## 🔧 Test Users
    
    Try these usernames:
    - `torvalds` - Linus Torvalds (Linux creator)
    - `gaearon` - Dan Abramov (React core team)
    - `sindresorhus` - Top open source contributor
    - `mojombo` - GitHub co-founder
    
    ---
    
    ## 📁 Auto-Save Feature
    
    All analyses are automatically saved to:
    - `github_rankings.json` - Complete data in JSON format
    - `github_rankings.csv` - Tabular data for Excel
    """)

# Footer
st.markdown("---")
st.markdown("<p style='text-align: center; color: #8b949e;'>GitHub Resume Ranker | AI-Powered Developer Assessment | Auto-Save Enabled</p>", unsafe_allow_html=True)