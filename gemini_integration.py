"""
Google Gemini API Integration for EduPilot
Provides AI-powered features like personalized content, quiz generation, and tutoring
"""

import os
import json
from typing import Dict, List, Optional

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    print("Warning: google-generativeai not installed. Gemini features will be disabled.")

# Initialize Gemini API
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', 'AIzaSyD9RQdN4rcbdHqDGxbsDonWsmG2C-oskZM')
if GEMINI_AVAILABLE and GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel('gemini-pro')
else:
    model = None

def is_gemini_available() -> bool:
    """Check if Gemini API is available"""
    return GEMINI_AVAILABLE and GEMINI_API_KEY and model is not None

def generate_personalized_content(user_preferences: Dict, day_topic: str, day_summary: str) -> str:
    """
    Generate personalized learning content based on user preferences
    
    Args:
        user_preferences: Dict with learning_style, subject, topic, difficulty_level
        day_topic: Current day's topic
        day_summary: Current day's summary
    
    Returns:
        Personalized content string
    """
    if not is_gemini_available():
        return f"Learn about {day_topic}. {day_summary}"
    
    try:
        prompt = f"""
        Create personalized learning content for a student with these preferences:
        - Learning Style: {user_preferences.get('learning_style', 'Blended')}
        - Subject: {user_preferences.get('subject', 'General')}
        - Difficulty Level: {user_preferences.get('difficulty_level', 'Beginner')}
        
        Today's Topic: {day_topic}
        Summary: {day_summary}
        
        Provide a brief, engaging introduction (2-3 sentences) that adapts to their learning style.
        Make it encouraging and relevant to their chosen subject area.
        """
        
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"Error generating personalized content: {e}")
        return f"Learn about {day_topic}. {day_summary}"

def generate_quiz_question(day_topic: str, day_summary: str, difficulty: str = "Beginner") -> Dict:
    """
    Generate an AI-powered quiz question for a curriculum day
    
    Args:
        day_topic: The topic of the day
        day_summary: Summary of the day's content
        difficulty: Difficulty level (Beginner, Intermediate, Advanced)
    
    Returns:
        Dict with 'question' and 'answer' keys
    """
    if not is_gemini_available():
        return {
            'question': f'What is the main concept covered in {day_topic}?',
            'answer': f'The main concept is {day_topic.lower()}.'
        }
    
    try:
        prompt = f"""
        Generate a quiz question for a {difficulty} level student learning about:
        Topic: {day_topic}
        Summary: {day_summary}
        
        Create one thoughtful question and provide a clear, concise answer.
        Format your response as JSON with "question" and "answer" keys.
        """
        
        response = model.generate_content(prompt)
        text = response.text.strip()
        
        # Try to parse JSON from response
        try:
            # Remove markdown code blocks if present
            if '```json' in text:
                text = text.split('```json')[1].split('```')[0].strip()
            elif '```' in text:
                text = text.split('```')[1].split('```')[0].strip()
            
            result = json.loads(text)
            return {
                'question': result.get('question', f'What is the main concept covered in {day_topic}?'),
                'answer': result.get('answer', f'The main concept is {day_topic.lower()}.')
            }
        except json.JSONDecodeError:
            # Fallback if JSON parsing fails
            lines = text.split('\n')
            question = lines[0].replace('Question:', '').strip() if lines else f'What is the main concept covered in {day_topic}?'
            answer = lines[1].replace('Answer:', '').strip() if len(lines) > 1 else f'The main concept is {day_topic.lower()}.'
            return {'question': question, 'answer': answer}
    except Exception as e:
        print(f"Error generating quiz question: {e}")
        return {
            'question': f'What is the main concept covered in {day_topic}?',
            'answer': f'The main concept is {day_topic.lower()}.'
        }

def get_ai_tutoring_assistance(user_question: str, context: str = "") -> str:
    """
    Get AI tutoring assistance for user questions
    
    Args:
        user_question: The user's question
        context: Optional context about what they're learning
    
    Returns:
        AI-generated response
    """
    if not is_gemini_available():
        return "I'm sorry, AI tutoring is currently unavailable. Please refer to the course materials."
    
    try:
        prompt = f"""
        You are a helpful AI tutor. A student is asking:
        "{user_question}"
        
        {f"Context: {context}" if context else ""}
        
        Provide a clear, educational, and encouraging response. Keep it concise (2-3 sentences).
        """
        
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"Error getting AI tutoring: {e}")
        return "I'm sorry, I couldn't process your question right now. Please try again later."

def generate_study_plan(user_preferences: Dict, progress: Dict) -> str:
    """
    Generate a personalized study plan based on user progress and preferences
    
    Args:
        user_preferences: User's learning preferences
        progress: User's progress dictionary
    
    Returns:
        Personalized study plan text
    """
    if not is_gemini_available():
        completed = sum(1 for v in progress.values() if v)
        remaining = 30 - completed
        return f"You've completed {completed} days. Keep going! {remaining} days remaining."
    
    try:
        completed = sum(1 for v in progress.values() if v)
        remaining = 30 - completed
        
        prompt = f"""
        Create a personalized study plan for a student who:
        - Learning Style: {user_preferences.get('learning_style', 'Blended')}
        - Difficulty Level: {user_preferences.get('difficulty_level', 'Beginner')}
        - Has completed {completed} out of 30 days
        - Has {remaining} days remaining
        
        Provide 2-3 encouraging sentences with a study tip tailored to their learning style.
        """
        
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"Error generating study plan: {e}")
        completed = sum(1 for v in progress.values() if v)
        remaining = 30 - completed
        return f"You've completed {completed} days. Keep going! {remaining} days remaining."

