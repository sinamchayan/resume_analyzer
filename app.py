import streamlit as st
import pdfplumber
from docx import Document
import io
from ibm_watson import NaturalLanguageUnderstandingV1
from ibm_cloud_sdk_core.authenticators import IAMAuthenticator

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="AI-Powered Resume Analyzer",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- WATSON API CONFIGURATION ---
# IMPORTANT: In a real product, use Streamlit Secrets (st.secrets) to store these!
API_KEY = "HpmfZu2fUPdf82VWHlTzbZsoI12kOdIxUm8mmlL6V5Sg"  # ⚠️ PASTE YOUR IBM WATSON API KEY HERE
API_URL = "https://api.eu-de.natural-language-understanding.watson.cloud.ibm.com/instances/5d7d4b99-bcda-4e9f-8e0a-33430f377725"  # ⚠️ PASTE YOUR IBM WATSON URL HERE

# --- EXPANDED JOB DATABASE ---
# A more diverse list of jobs for better matching.
SAMPLE_JOBS = [
    {
        "title": "Full Stack Developer", "company": "TechVerse Innovations",
        "skills": ['python', 'javascript', 'react', 'nodejs', 'mongodb', 'docker', 'aws', 'git', 'restful apis']
    },
    {
        "title": "Senior Machine Learning Engineer", "company": "NeuralNext AI",
        "skills": ['python', 'tensorflow', 'pytorch', 'scikit-learn', 'deep learning', 'nlp', 'computer vision',
                   'aws sagemaker', 'sql']
    },
    {
        "title": "Digital Marketing Intern", "company": "BrandSpark Media",
        "skills": ['seo', 'sem', 'google analytics', 'social media marketing', 'streamlit run main.pycontent creation', 'email marketing',
                   'communication']
    },
    {
        "title": "Product Manager", "company": "AgileMinds Inc.",
        "skills": ['product strategy', 'agile methodologies', 'scrum', 'user research', 'market analysis',
                   'roadmap planning', 'jira']
    },
    {
        "title": "UI/UX Designer", "company": "CreativeCanvas",
        "skills": ['figma', 'adobe xd', 'sketch', 'user interface design', 'user experience', 'wireframing',
                   'prototyping', 'user research']
    },
    {
        "title": "Junior Data Scientist", "company": "DataCorp",
        "skills": ['python', 'sql', 'machine learning', 'data analysis', 'pandas', 'numpy', 'scikit-learn',
                   'matplotlib', 'communication']
    },
    {
        "title": "DevOps Engineer", "company": "InfraCloud Solutions",
        "skills": ['aws', 'azure', 'docker', 'kubernetes', 'ci/cd', 'terraform', 'ansible', 'jenkins', 'linux']
    }
]


# --- HELPER FUNCTIONS ---

def extract_text_from_file(uploaded_file):
    """Extracts text from uploaded PDF or DOCX file."""
    if uploaded_file.name.endswith('.pdf'):
        try:
            with pdfplumber.open(uploaded_file) as pdf:
                return "".join(page.extract_text() for page in pdf.pages if page.extract_text())
        except Exception as e:
            st.error(f"Error reading PDF: {e}")
            return None
    elif uploaded_file.name.endswith('.docx'):
        try:
            doc = Document(io.BytesIO(uploaded_file.getvalue()))
            return "\n".join([para.text for para in doc.paragraphs])
        except Exception as e:
            st.error(f"Error reading DOCX: {e}")
            return None
    return None


def analyze_text_with_watson(text):
    """Calls IBM Watson NLU API to get keywords."""
    if not API_KEY or API_KEY == "YOUR_API_KEY" or not API_URL:
        st.error("Watson API Key/URL is not configured. Please add it to the script.")
        return None
    try:
        authenticator = IAMAuthenticator(API_KEY)
        nlu = NaturalLanguageUnderstandingV1(version='2022-04-07', authenticator=authenticator)
        nlu.set_service_url(API_URL)
        response = nlu.analyze(
            text=text,
            features={'keywords': {'limit': 75}}
        ).get_result()
        return {keyword['text'].lower() for keyword in response['keywords']}
    except Exception as e:
        st.error(f"Error calling Watson API: {e}")
        return None


def calculate_match_scores(resume_skills):
    """Calculates match scores for all sample jobs."""
    if not resume_skills:
        return []

    matched_jobs = []
    for job in SAMPLE_JOBS:
        job_skill_set = set(job['skills'])
        matched_skills = resume_skills.intersection(job_skill_set)

        # Avoid division by zero
        if not job_skill_set:
            score = 0
        else:
            score = int((len(matched_skills) / len(job_skill_set)) * 100)

        # Only consider jobs with a reasonable match
        if score > 15:
            job_details = {
                "title": job['title'],
                "company": job['company'],
                "score": score,
                "matched_skills": list(matched_skills),
                "missing_skills": list(job_skill_set - matched_skills)
            }
            matched_jobs.append(job_details)

    # Sort by score in descending order
    return sorted(matched_jobs, key=lambda x: x['score'], reverse=True)


# --- STREAMLIT UI ---

# Custom CSS for styling
st.markdown("""
<style>
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        padding-left: 5rem;
        padding-right: 5rem;
    }
    .st-emotion-cache-1y4p8pa {
        max-width: 100%;
    }
    .st-emotion-cache-1v0mbdj > img {
        border-radius: 0.5rem;
    }
    .stMetric {
        background-color: #F0F2F6;
        border-radius: 0.5rem;
        padding: 1rem;
        border: 1px solid #E0E0E0;
    }
    .st-emotion-cache-1aehpv {
        display: none;
    }
</style>
""", unsafe_allow_html=True)

# --- HEADER ---
st.title("AI-Powered Resume Analyzer")
st.markdown("---")

# --- MAIN LANDING PAGE ---
col1, col2 = st.columns([1.5, 1], gap="large")

with col1:
    st.header("Track Your Applications & Resume Ratings")
    st.write(
        "Upload your resume in PDF or DOCX format. Our AI will analyze your skills and match you with the best job opportunities from our database.")

    uploaded_file = st.file_uploader(
        "Click here to upload your resume",
        type=['pdf', 'docx'],
        label_visibility="collapsed"
    )

with col2:
    # This is a placeholder for the image on the right
    st.image("https://i.imgur.com/uJ86Efd.png", use_column_width=True)

# --- ANALYSIS AND RESULTS ---
if uploaded_file:
    # Store results in session state to prevent re-running on every interaction
    if 'analysis_results' not in st.session_state or st.session_state.get('uploaded_filename') != uploaded_file.name:
        with st.spinner("Analyzing your resume... This may take a moment. 🧠"):
            resume_text = extract_text_from_file(uploaded_file)
            if resume_text:
                resume_skills = analyze_text_with_watson(resume_text)
                if resume_skills:
                    matched_jobs = calculate_match_scores(resume_skills)
                    st.session_state.analysis_results = matched_jobs
                    st.session_state.uploaded_filename = uploaded_file.name
                else:
                    st.session_state.analysis_results = "error"
            else:
                st.session_state.analysis_results = "error"
        st.rerun()

# Display results if they exist in the session state
if 'analysis_results' in st.session_state:
    results = st.session_state.analysis_results
    st.markdown("---")
    st.header("Your Job Matches")

    if results == "error":
        st.error("Could not analyze the resume. Please try another file.")
    elif not results:
        st.warning(
            "We couldn't find any strong job matches based on your resume. Consider highlighting more industry-standard skills.")
    else:
        # Create columns for the cards
        cols = st.columns(3)
        for i, match in enumerate(results):
            with cols[i % 3]:
                with st.container(border=True):
                    st.subheader(match['title'])
                    st.write(match['company'])
                    st.metric(label="Match Score", value=f"{match['score']}%")
                    with st.expander("See details"):
                        st.markdown("**✅ Skills Matched:**")
                        st.write(", ".join(f"`{s}`" for s in match['matched_skills']) or "None")
                        st.markdown("**🔧 Skills to Develop:**")
                        st.write(", ".join(f"`{s}`" for s in match['missing_skills']) or "None")