"""
Smart Chatbot API Integration
Supports: OpenAI, Groq, and other AI providers
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional
import os
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()

# Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
AI_PROVIDER = os.getenv("AI_PROVIDER", "groq")

class ChatMessage(BaseModel):
    message: str
    history: Optional[List[Dict]] = []
    systemPrompt: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    provider: str
    tokens_used: Optional[int] = None

@router.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(chat_request: ChatMessage):
    try:
        if AI_PROVIDER == "groq" and GROQ_API_KEY:
            response = await chat_with_groq(chat_request)
        elif AI_PROVIDER == "openai" and OPENAI_API_KEY:
            response = await chat_with_openai(chat_request)
        else:
            response = get_smart_local_response(chat_request.message)
            return ChatResponse(response=response, provider="local")
        
        return response
    
    except Exception as e:
        print(f"Chat API Error: {e}")
        response = get_smart_local_response(chat_request.message)
        return ChatResponse(response=response, provider="local_fallback")

async def chat_with_groq(chat_request: ChatMessage) -> ChatResponse:
    try:
        from groq import Groq
        
        client = Groq(api_key=GROQ_API_KEY)
        
        messages = []
        
        if chat_request.systemPrompt:
            messages.append({"role": "system", "content": chat_request.systemPrompt})
        
        for msg in chat_request.history[-10:]:
            messages.append({"role": msg.get("role", "user"), "content": msg.get("content", "")})
        
        messages.append({"role": "user", "content": chat_request.message})
        
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            temperature=0.7,
            max_tokens=500,
            top_p=1,
            stream=False
        )
        
        response_text = completion.choices[0].message.content
        tokens_used = completion.usage.total_tokens if hasattr(completion, 'usage') else None
        
        return ChatResponse(response=response_text, provider="groq", tokens_used=tokens_used)
    
    except Exception as e:
        print(f"Groq API Error: {e}")
        raise

async def chat_with_openai(chat_request: ChatMessage) -> ChatResponse:
    try:
        from openai import OpenAI
        
        client = OpenAI(api_key=OPENAI_API_KEY)
        
        messages = []
        
        if chat_request.systemPrompt:
            messages.append({"role": "system", "content": chat_request.systemPrompt})
        
        for msg in chat_request.history[-10:]:
            messages.append({"role": msg.get("role", "user"), "content": msg.get("content", "")})
        
        messages.append({"role": "user", "content": chat_request.message})
        
        completion = client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=messages,
            temperature=0.7,
            max_tokens=500
        )
        
        response_text = completion.choices[0].message.content
        tokens_used = completion.usage.total_tokens
        
        return ChatResponse(response=response_text, provider="openai", tokens_used=tokens_used)
    
    except Exception as e:
        print(f"OpenAI API Error: {e}")
        raise

def get_smart_local_response(message: str) -> str:
    msg = message.lower()
    
    if any(word in msg for word in ['خدمات', 'ما هي', 'ماذا تقدم']):
        return """نحن نقدم نظام النمو البحثي المتكامل من 5 محركات:

🔍 SEO Engine - تحسين محركات البحث
🤖 AI Visibility Engine - الظهور في ChatGPT وGemini
🎯 Ads Engine - إعلانات ذكية
📝 Content Engine - محتوى متعدد القنوات
⭐ Trust Engine - إدارة السمعة

كل محرك يعمل مع الآخر لضمان نمو مستمر بنسبة +320%!"""
    
    if any(word in msg for word in ['سعر', 'تكلفة', 'باقات', 'كم']):
        return """لدينا 3 باقات تناسب جميع الاحتياجات:

✅ الباقة الأساسية - مجانية
⭐ الباقة الاحترافية - 2,499 ريال/شهر
🚀 باقة التشغيل الكامل - حسب الطلب

هل تريد معرفة تفاصيل باقة معينة؟"""
    
    if any(word in msg for word in ['كيف أبدأ', 'البداية', 'الخطوات']):
        return """البداية سهلة جداً! 🚀

1️⃣ احصل على تحليل مجاني لموقعك
2️⃣ نضع خطة عمل مخصصة لك
3️⃣ نبدأ التنفيذ خلال 48 ساعة
4️⃣ تتابع النتائج لحظياً

هل تريد البدء بالتحليل المجاني الآن؟"""
    
    if any(word in msg for word in ['استشارة', 'موعد', 'حجز']):
        return """رائع! 🎉

يمكنك حجز استشارة مجانية الآن:

📞 املأ النموذج في الأسفل
💬 أو تواصل معنا مباشرة على واتساب

سيتواصل معك أحد خبرائنا خلال ساعات.

هل تريد ملء النموذج الآن؟"""
    
    return """شكراً لسؤالك! 🙏

يمكنني مساعدتك في:

📋 معرفة خدماتنا والمحركات الخمسة
💰 الاطلاع على الأسعار والباقات
🚀 البدء بتحليل مجاني
📞 حجز استشارة مع خبير

ما الذي تريد معرفته بالتحديد؟"""
