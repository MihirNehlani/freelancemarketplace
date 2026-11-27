import io
import json
import os
import re
import requests
from datetime import datetime

from django.conf import settings
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST, require_GET
from django.contrib.auth.decorators import login_required

# ReportLab imports
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

GEMINI_MODELS = [
    'gemini-3.5-flash',
    'gemini-3.1-flash-lite',
    'gemini-3-flash-preview',
    'gemini-flash-latest',
    'gemini-flash-lite-latest',
    'gemma-4-31b-it',
    'gemma-4-26b-a4b-it',
]

def get_system_prompt(user_role='client', username='User'):
    if user_role == 'client':
        role_instructions = (
            "You are assisting a CLIENT on ApexLancer. "
            "Help them write high-converting project descriptions, structure milestone budgets, define technical requirements, "
            "and evaluate freelancer proposals effectively."
        )
    elif user_role == 'freelancer':
        role_instructions = (
            "You are assisting a FREELANCER on ApexLancer. "
            "Help them draft winning proposal pitches, highlight their technical strengths, suggest realistic timelines and rates, "
            "and stand out to hiring clients."
        )
    else:
        role_instructions = "You are assisting a user on ApexLancer Freelance Marketplace."

    return (
        "You are Apex AI, the intelligent pair-programming and freelance marketplace assistant for ApexLancer.\n"
        f"The current logged-in user is @{username} (Role: {user_role.upper()}).\n\n"
        f"{role_instructions}\n\n"
        "Guidelines:\n"
        "1. Be concise, highly professional, encouraging, and actionable.\n"
        "2. Format answers with clean markdown (bullet points, bold text, code blocks if writing tech specs).\n"
        "3. Provide ready-to-use snippets when the user asks for project scopes, milestones, or proposal pitches.\n"
        "4. Emphasize ApexLancer's safe escrow milestone contracts when discussing payments.\n"
    )

def extract_json_spec(raw_text):
    """
    Resilient JSON parser that extracts project specification from any LLM response format.
    """
    if not raw_text:
        return None

    cleaned = raw_text.strip()
    # Strip markdown code blocks
    cleaned = re.sub(r'^```(?:json)?\s*', '', cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r'```\s*$', '', cleaned, flags=re.MULTILINE).strip()

    # Direct parse attempt
    try:
        data = json.loads(cleaned, strict=False)
        if isinstance(data, dict) and (data.get('title') or data.get('description')):
            return data
    except Exception:
        pass

    # Extract matching outermost { ... }
    match = re.search(r'(\{[\s\S]*\})', cleaned)
    if match:
        json_str = match.group(1)
        # Remove trailing commas before closing braces/brackets
        json_str = re.sub(r',\s*([\}\]])', r'\1', json_str)
        try:
            data = json.loads(json_str, strict=False)
            if isinstance(data, dict):
                return data
        except Exception:
            pass

    # Regex based extraction fallback
    spec = {}
    title_m = re.search(r'"title"\s*:\s*"([^"]+)"', raw_text)
    if title_m: spec['title'] = title_m.group(1)

    cat_m = re.search(r'"category"\s*:\s*"([^"]+)"', raw_text)
    if cat_m: spec['category'] = cat_m.group(1)

    dur_m = re.search(r'"duration"\s*:\s*"([^"]+)"', raw_text)
    if dur_m: spec['duration'] = dur_m.group(1)

    skills_m = re.search(r'"skills_required"\s*:\s*"([^"]+)"', raw_text)
    if skills_m: spec['skills_required'] = skills_m.group(1)

    pay_m = re.search(r'"payment_model"\s*:\s*"([^"]+)"', raw_text)
    if pay_m: spec['payment_model'] = pay_m.group(1)

    budget_m = re.search(r'"budget"\s*:\s*([0-9\.]+)', raw_text)
    if budget_m:
        try:
            spec['budget'] = float(budget_m.group(1))
        except ValueError:
            pass

    desc_m = re.search(r'"description"\s*:\s*"([\s\S]*?)"\s*,\s*"(?:skills|payment|budget|milestones)', raw_text)
    if desc_m:
        raw_desc = desc_m.group(1)
        spec['description'] = raw_desc.replace('\\n', '\n').replace('\\"', '"')

    # Milestones regex extraction
    ms_m = re.search(r'"milestones"\s*:\s*(\[[\s\S]*?\])', raw_text)
    if ms_m:
        try:
            ms_json = re.sub(r',\s*\]', ']', ms_m.group(1))
            spec['milestones'] = json.loads(ms_json, strict=False)
        except Exception:
            pass

    if spec.get('title') or spec.get('description'):
        return spec

    return None

def generate_smart_fallback_spec(prompt_input):
    """
    Intelligent rule-based fallback project architect to guarantee 100% reliability
    when AI API quotas are temporarily exhausted.
    """
    text = prompt_input.strip()
    low = text.lower()

    # Extract budget if mentioned
    budget = 4500
    budget_m = re.search(r'[₹\$]\s*([0-9,]+(?:\.[0-9]+)?)', text)
    if not budget_m:
        budget_m = re.search(r'([0-9,]+)\s*(?:usd|dollars|inr|rs|rupees|[₹\$])', text, re.IGNORECASE)
    if not budget_m:
        budget_m = re.search(r'\b([0-9]+)\s*k\b', text, re.IGNORECASE)

    if budget_m:
        try:
            val_str = budget_m.group(1).replace(',', '')
            val = float(val_str)
            if 'k' in budget_m.group(0).lower():
                val = val * 1000
            if val >= 100:
                budget = int(val)
        except ValueError:
            pass

    # Determine domain & category
    category = "Web Development"
    duration = "1 to 3 months"
    skills = "React, Node.js, PostgreSQL, REST APIs, TailwindCSS"

    if any(k in low for k in ['telemedicine', 'doctor', 'hospital', 'health', 'clinic', 'patient', 'medical']):
        category = "Mobile Applications"
        title = "Telehealth & Doctor E-Prescription Platform with Video Consultations"
        skills = "Flutter / React Native, WebRTC, Node.js, Stripe API, HIPAA Compliance, PostgreSQL"
        duration = "1 to 3 months"
        description = (
            "### Project Overview\n"
            "We are seeking an experienced full-stack developer or agency to build a secure, HIPAA-compliant Telemedicine & E-Prescription platform. "
            "The platform allows patients to schedule on-demand and appointment-based video consultations with certified healthcare providers, "
            "receive digitally signed prescriptions, and process medical payments seamlessly.\n\n"
            "### Core Technical Deliverables\n"
            "1. **Real-time Video Calling**: High-definition, peer-to-peer WebRTC video/audio consultation with screen sharing and chat.\n"
            "2. **Doctor & Patient Portals**: Digital health records (EHR), calendar booking, patient intake forms, and prescription generation.\n"
            "3. **Payment & Billing Integration**: Stripe Connect integration for consultation fees, insurance co-pay, and automated doctor payouts.\n"
            "4. **Security & Compliance**: HIPAA compliance guidelines, end-to-end encryption for health records, and role-based access control (RBAC)."
        )
        milestones = [
            {"title": "Phase 1: Architecture, UI/UX Design & Database Setup", "amount": int(budget * 0.3)},
            {"title": "Phase 2: WebRTC Video Engine, Doctor Scheduling & Prescriptions", "amount": int(budget * 0.45)},
            {"title": "Phase 3: Stripe Payments, HIPAA Auditing & Deployment", "amount": int(budget * 0.25)}
        ]
    elif any(k in low for k in ['crypto', 'blockchain', 'solidity', 'nft', 'web3', 'token', 'smart contract', 'dex', 'dao']):
        category = "Blockchain & Smart Contracts"
        title = f"Web3 Decentralized Application: {text[:45].strip()}"
        skills = "Solidity, Hardhat, Ethers.js, React, Web3.js, Smart Contract Auditing"
        duration = "1 to 3 months"
        description = (
            f"### Project Overview\n"
            f"Build a secure decentralized Web3 platform based on: {text}.\n\n"
            "### Key Features\n"
            "1. Gas-optimized, audited smart contracts with ERC standards.\n"
            "2. Responsive Web3 frontend with WalletConnect, MetaMask, and Coinbase Wallet.\n"
            "3. Comprehensive unit testing and testnet deployment verification."
        )
        milestones = [
            {"title": "Phase 1: Smart Contract Architecture & Tokenomics", "amount": int(budget * 0.35)},
            {"title": "Phase 2: Frontend dApp Integration & Web3 Connectors", "amount": int(budget * 0.4)},
            {"title": "Phase 3: Security Audits, Mainnet Deployment & Verification", "amount": int(budget * 0.25)}
        ]
    elif any(k in low for k in ['ai', 'machine learning', 'llm', 'gpt', 'langchain', 'rag', 'chatbot', 'computer vision']):
        category = "AI & Machine Learning"
        title = f"AI-Powered Intelligent Solution: {text[:45].strip()}"
        skills = "Python, FastAPI, LangChain, OpenAI / Gemini API, React, Vector DB"
        duration = "1 to 3 months"
        description = (
            f"### Project Overview\n"
            f"Develop an enterprise AI application based on: {text}.\n\n"
            "### Key Features\n"
            "1. High-throughput AI pipeline with RAG vector search and LLM orchestration.\n"
            "2. Scalable backend API built with FastAPI and async task queues.\n"
            "3. Interactive frontend dashboard with real-time response streaming."
        )
        milestones = [
            {"title": "Phase 1: AI Pipeline, Vector Embeddings & Backend Setup", "amount": int(budget * 0.35)},
            {"title": "Phase 2: Frontend Dashboard & Real-time Integration", "amount": int(budget * 0.4)},
            {"title": "Phase 3: Performance Tuning, Testing & Cloud Deployment", "amount": int(budget * 0.25)}
        ]
    elif any(k in low for k in ['mobile', 'ios', 'android', 'flutter', 'react native', 'app']):
        category = "Mobile Applications"
        title = f"Cross-Platform Mobile App: {text[:45].strip()}"
        skills = "Flutter, React Native, Firebase, Node.js, PostgreSQL, Stripe"
        duration = "1 to 3 months"
        description = (
            f"### Project Overview\n"
            f"End-to-end development of a cross-platform mobile app: {text}.\n\n"
            "### Key Features\n"
            "1. Native-performance iOS & Android apps with modern UI/UX.\n"
            "2. Robust cloud backend with user authentication and payment processing.\n"
            "3. App Store & Google Play Store release preparation."
        )
        milestones = [
            {"title": "Phase 1: UI/UX Wireframes & Core App Architecture", "amount": int(budget * 0.35)},
            {"title": "Phase 2: API Integration, Payments & Core Features", "amount": int(budget * 0.4)},
            {"title": "Phase 3: QA Testing & App Store Submission", "amount": int(budget * 0.25)}
        ]
    else:
        title = f"Full-Stack Solution: {text[:50].strip()}"
        description = (
            f"### Project Overview\n"
            f"We are looking for a skilled developer to build: {text}.\n\n"
            "### Deliverables\n"
            "1. Modern, scalable frontend interface with responsive design.\n"
            "2. Secure backend API with database integration and authentication.\n"
            "3. Code delivery with documentation, testing, and deployment setup."
        )
        milestones = [
            {"title": "Phase 1: Architecture & Frontend Prototype", "amount": int(budget * 0.35)},
            {"title": "Phase 2: Core Development & Backend APIs", "amount": int(budget * 0.4)},
            {"title": "Phase 3: Testing, QA & Final Launch", "amount": int(budget * 0.25)}
        ]

    return {
        "title": title,
        "category": category,
        "duration": duration,
        "description": description,
        "skills_required": skills,
        "payment_model": "Fixed-Price Milestones",
        "budget": budget,
        "milestones": milestones
    }

@login_required
@require_POST
def chat_api(request):
    """
    Handles user chat messages to Gemini AI Assistant.
    """
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    user_message = data.get('message', '').strip()
    history = data.get('history', [])
    context = data.get('context', '')

    if not user_message:
        return JsonResponse({'status': 'error', 'message': 'Message cannot be empty.'}, status=400)

    api_key = getattr(settings, 'GEMINI_API_KEY', '') or os.getenv('GEMINI_API_KEY', '')

    user = request.user
    role = getattr(user, 'role', 'client')
    username = user.username or 'User'
    system_prompt = get_system_prompt(user_role=role, username=username)

    if context:
        system_prompt += f"\n\nCurrent Dashboard Context: {context}\n"

    # Build Gemini contents payload with history
    contents = []

    for turn in history[-6:]:
        turn_role = turn.get('role', 'user')
        turn_text = turn.get('content', '').strip()
        if turn_text:
            contents.append({
                'role': 'user' if turn_role == 'user' else 'model',
                'parts': [{'text': turn_text}]
            })

    # Add current user message
    contents.append({
        'role': 'user',
        'parts': [{'text': f"{user_message}"}]
    })

    payload = {
        'system_instruction': {
            'parts': [{'text': system_prompt}]
        },
        'contents': contents,
        'generationConfig': {
            'temperature': 0.7,
            'maxOutputTokens': 1024,
        }
    }

    ai_reply = None
    last_error = None

    if api_key:
        for model_name in GEMINI_MODELS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
            try:
                resp = requests.post(url, json=payload, timeout=18)
                if resp.status_code == 200:
                    result = resp.json()
                    candidates = result.get('candidates', [])
                    if candidates:
                        parts = candidates[0].get('content', {}).get('parts', [])
                        if parts and 'text' in parts[0]:
                            ai_reply = parts[0]['text'].strip()
                            break
                else:
                    last_error = resp.text
            except Exception as e:
                last_error = str(e)
                continue

    if ai_reply:
        return JsonResponse({
            'status': 'success',
            'reply': ai_reply,
            'user_role': role
        })
    else:
        # Graceful fallback response
        fallback_reply = (
            f"Hello @{username}! I received your query. "
            "I'm ready to help you draft your project specs, organize milestone budgets, and review top freelancer bids on ApexLancer. "
            "Feel free to ask for specific requirements, rate suggestions, or technical stack advice!"
        )
        return JsonResponse({
            'status': 'success',
            'reply': fallback_reply,
            'user_role': role
        })


@login_required
@require_POST
def generate_project_spec_api(request):
    """
    Takes client's rough idea and generates a structured, high-converting project specification.
    Returns JSON with title, category, duration, description, skills_required, payment_model, budget, and milestones.
    """
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    prompt_input = data.get('prompt', '').strip()
    if not prompt_input:
        return JsonResponse({'status': 'error', 'message': 'Please enter a rough project idea or brief description.'}, status=400)

    api_key = getattr(settings, 'GEMINI_API_KEY', '') or os.getenv('GEMINI_API_KEY', '')

    system_instruction = (
        "You are an elite Software Architect and Technical Recruiter on ApexLancer. "
        "Transform the client's rough notes into a comprehensive, highly attractive project specification. "
        "Return ONLY a valid JSON object without markdown fences or backticks. "
        "JSON Schema:\n"
        "{\n"
        '  "title": "Clear, appealing, professional project title",\n'
        '  "category": "One choice from: \'Blockchain & Smart Contracts\', \'AI & Machine Learning\', \'Web Development\', \'Mobile Applications\', \'Design & UI/UX\', \'Other\'",\n'
        '  "duration": "One choice from: \'Less than 1 month\', \'1 to 3 months\', \'3 to 6 months\', \'More than 6 months\'",\n'
        '  "description": "Comprehensive structured project brief with Project Overview, Key Architecture & Features, and Deliverables.",\n'
        '  "skills_required": "Comma-separated list of 4-7 relevant technical skills",\n'
        '  "payment_model": "Fixed-Price Milestones",\n'
        '  "budget": 5000,\n'
        '  "milestones": [\n'
        '    {"title": "Phase 1: Architecture & Core Setup", "amount": 1500},\n'
        '    {"title": "Phase 2: Feature Development & Integration", "amount": 2000},\n'
        '    {"title": "Phase 3: QA, Security & Production Launch", "amount": 1500}\n'
        '  ]\n'
        "}"
    )

    payload = {
        'contents': [{
            'role': 'user',
            'parts': [{'text': f"{system_instruction}\n\nClient Rough Idea:\n{prompt_input}"}]
        }],
        'generationConfig': {
            'temperature': 0.3,
            'maxOutputTokens': 2000,
            'responseMimeType': 'application/json'
        }
    }

    raw_response = None
    last_error = None

    if api_key:
        for model_name in GEMINI_MODELS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
            try:
                resp = requests.post(url, json=payload, timeout=20)
                if resp.status_code == 200:
                    result = resp.json()
                    candidates = result.get('candidates', [])
                    if candidates:
                        parts = candidates[0].get('content', {}).get('parts', [])
                        if parts and 'text' in parts[0]:
                            raw_response = parts[0]['text'].strip()
                            break
                else:
                    last_error = resp.text
            except Exception as e:
                last_error = str(e)
                continue

    spec = extract_json_spec(raw_response) if raw_response else None

    # If AI API is exhausted or parsing fails, use smart domain fallback
    if not spec:
        spec = generate_smart_fallback_spec(prompt_input)

    # Validate category
    valid_categories = ['Blockchain & Smart Contracts', 'AI & Machine Learning', 'Web Development', 'Mobile Applications', 'Design & UI/UX', 'Other']
    if spec.get('category') not in valid_categories:
        # Heuristic category matching
        low_cat = str(spec.get('category', '')).lower()
        if 'mobile' in low_cat or 'app' in low_cat or 'ios' in low_cat or 'android' in low_cat:
            spec['category'] = 'Mobile Applications'
        elif 'blockchain' in low_cat or 'crypto' in low_cat or 'smart' in low_cat or 'nft' in low_cat:
            spec['category'] = 'Blockchain & Smart Contracts'
        elif 'ai' in low_cat or 'machine' in low_cat or 'gpt' in low_cat or 'llm' in low_cat:
            spec['category'] = 'AI & Machine Learning'
        elif 'design' in low_cat or 'ui' in low_cat or 'ux' in low_cat:
            spec['category'] = 'Design & UI/UX'
        else:
            spec['category'] = 'Web Development'

    # Validate duration
    valid_durations = ['Less than 1 month', '1 to 3 months', '3 to 6 months', 'More than 6 months']
    if spec.get('duration') not in valid_durations:
        spec['duration'] = '1 to 3 months'

    if not spec.get('payment_model'):
        spec['payment_model'] = 'Fixed-Price Milestones'

    if not spec.get('budget'):
        spec['budget'] = 4500

    if not spec.get('milestones') or not isinstance(spec['milestones'], list) or len(spec['milestones']) == 0:
        b = float(spec.get('budget', 4500))
        spec['milestones'] = [
            {"title": "Phase 1: Architecture, UI/UX Wireframes & Database Design", "amount": int(b * 0.3)},
            {"title": "Phase 2: Core Feature Implementation, APIs & Integrations", "amount": int(b * 0.45)},
            {"title": "Phase 3: QA Testing, Security Audits & Production Deployment", "amount": int(b * 0.25)}
        ]

    return JsonResponse({
        'status': 'success',
        'spec': spec
    })


@login_required
def export_project_pdf(request):
    """
    Generates and exports a project specification as a PDF file using ReportLab.
    Accepts GET or POST with project fields.
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body.decode('utf-8'))
        except Exception:
            data = request.POST
    else:
        data = request.GET

    title = data.get('title') or 'ApexLancer Project Specification'
    category = data.get('category') or 'Web Development'
    duration = data.get('duration') or '1 to 3 months'
    description = data.get('description') or 'No description provided.'
    skills_required = data.get('skills_required') or 'General Software Development'
    payment_model = data.get('payment_model') or 'Fixed-Price Milestones'
    budget = data.get('budget') or '0'
    milestones = data.get('milestones', [])
    if isinstance(milestones, str):
        try:
            milestones = json.loads(milestones)
        except Exception:
            milestones = []

    client_name = request.user.username if request.user.is_authenticated else 'ApexLancer Client'

    # Build PDF buffer
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    # Custom styles
    brand_title_style = ParagraphStyle(
        'BrandTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#0f172a')
    )

    brand_subtitle_style = ParagraphStyle(
        'BrandSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#10b981')
    )

    section_heading_style = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=16,
        textColor=colors.HexColor('#0f172a'),
        spaceAfter=6,
        spaceBefore=14
    )

    body_text_style = ParagraphStyle(
        'BodyTextCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor('#334155')
    )

    table_header_style = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.white
    )

    table_cell_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor('#1e293b')
    )

    elements = []

    # 1. Header Banner
    header_table_data = [
        [
            Paragraph("<b>APEXLANCER</b>", brand_title_style),
            Paragraph("<b>AI PROJECT SPECIFICATION &amp; BRIEF</b><br/><font color='#64748b'>Generated via Apex AI (Google Gemini)</font>", brand_subtitle_style)
        ]
    ]
    header_table = Table(header_table_data, colWidths=[200, 332])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ALIGN', (1,0), (1,0), 'RIGHT'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
    ]))
    elements.append(header_table)
    elements.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#10b981'), spaceAfter=14))

    # 2. Project Title & Overview
    elements.append(Paragraph(f"<b>{title}</b>", brand_title_style))
    elements.append(Spacer(1, 10))

    # 3. Key Project Metadata Table
    try:
        formatted_budget = f"₹{float(budget):,.2f} INR"
    except Exception:
        formatted_budget = f"₹{budget} INR"

    now_str = datetime.now().strftime("%B %d, %Y")
    meta_data = [
        [
            Paragraph("<b>Client / Posted By:</b>", table_cell_style),
            Paragraph(f"@{client_name}", table_cell_style),
            Paragraph("<b>Target Category:</b>", table_cell_style),
            Paragraph(str(category), table_cell_style)
        ],
        [
            Paragraph("<b>Estimated Duration:</b>", table_cell_style),
            Paragraph(str(duration), table_cell_style),
            Paragraph("<b>Payment Model:</b>", table_cell_style),
            Paragraph(str(payment_model), table_cell_style)
        ],
        [
            Paragraph("<b>Total Escrow Budget:</b>", table_cell_style),
            Paragraph(f"<b><font color='#059669'>{formatted_budget}</font></b>", table_cell_style),
            Paragraph("<b>Date Generated:</b>", table_cell_style),
            Paragraph(now_str, table_cell_style)
        ],
        [
            Paragraph("<b>Required Skills:</b>", table_cell_style),
            Paragraph(str(skills_required), table_cell_style),
            Paragraph("<b>Escrow Protection:</b>", table_cell_style),
            Paragraph("Enabled (Milestone-based)", table_cell_style)
        ]
    ]
    meta_table = Table(meta_data, colWidths=[120, 146, 120, 146])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    elements.append(meta_table)
    elements.append(Spacer(1, 14))

    # 4. Detailed Project Description
    elements.append(Paragraph("<b>1. Detailed Scope &amp; Technical Requirements</b>", section_heading_style))
    
    desc_paragraphs = str(description).split('\n')
    for p in desc_paragraphs:
        p_clean = p.strip()
        if p_clean:
            p_formatted = p_clean.replace('**', '<b>', 1)
            while '**' in p_formatted:
                p_formatted = p_formatted.replace('**', '</b>', 1).replace('**', '<b>', 1)
            elements.append(Paragraph(p_formatted, body_text_style))
            elements.append(Spacer(1, 4))

    elements.append(Spacer(1, 10))

    # 5. Milestone Breakdown Table
    elements.append(Paragraph("<b>2. Suggested Milestone Deliverables &amp; Escrow Plan</b>", section_heading_style))

    if milestones and len(milestones) > 0:
        milestone_rows = [
            [
                Paragraph("<b>Phase / Milestone Deliverable</b>", table_header_style),
                Paragraph("<b>Escrow Amount (₹ INR)</b>", table_header_style),
                Paragraph("<b>Status / Verification</b>", table_header_style)
            ]
        ]
        for idx, m in enumerate(milestones, start=1):
            m_title = m.get('title') if isinstance(m, dict) else str(m)
            m_amount = m.get('amount', 0) if isinstance(m, dict) else 0
            try:
                m_amount_str = f"₹{float(m_amount):,.2f}"
            except Exception:
                m_amount_str = f"₹{m_amount}"

            milestone_rows.append([
                Paragraph(f"<b>Milestone {idx}:</b> {m_title}", table_cell_style),
                Paragraph(m_amount_str, table_cell_style),
                Paragraph("Pre-Funded Escrow", table_cell_style)
            ])

        m_table = Table(milestone_rows, colWidths=[310, 110, 112])
        m_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
            ('LEFTPADDING', (0,0), (-1,-1), 8),
            ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ]))
        elements.append(m_table)
    else:
        elements.append(Paragraph("<i>Single-phase delivery or custom milestone schedule to be finalized upon contract agreement.</i>", body_text_style))

    elements.append(Spacer(1, 20))

    # 6. Terms & Escrow Assurance Footer
    footer_box = [
        [
            Paragraph(
                "<b>ApexLancer Escrow Guarantee:</b> All contract milestones are secured via smart contract escrow. "
                "Funds are only released to freelancers upon client code review and automated CI validation.",
                ParagraphStyle('FooterNotice', parent=styles['Normal'], fontName='Helvetica', fontSize=7.5, leading=11, textColor=colors.HexColor('#64748b'))
            )
        ]
    ]
    f_table = Table(footer_box, colWidths=[532])
    f_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f1f5f9')),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    elements.append(KeepTogether([f_table]))

    doc.build(elements)

    pdf_value = buffer.getvalue()
    buffer.close()

    filename = f"ApexLancer_Project_Spec_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    response = HttpResponse(pdf_value, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
