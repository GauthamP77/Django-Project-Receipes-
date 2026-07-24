from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from .models import *
from datetime import datetime
from groq import Groq
from django.conf import settings
import traceback, sys, os, json, re, requests
import threading


GROQ_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_KEY:
    raise RuntimeError("GROQ_API_KEY environment variable is required")
client = Groq(api_key=GROQ_KEY)

def get_weather_data(place):
    """Fetch current weather data for a place using Open-Meteo API (free, no key required)"""
    try:
        city_name = place.split(",")[0].strip()
        
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city_name}&count=1&language=en&format=json"
        geo_response = requests.get(geo_url, timeout=10)
        
        if geo_response.status_code != 200:
            print(f"Geocoding failed: {geo_response.status_code}", file=sys.stderr)
            return None
            
        geo_data = geo_response.json()
        
        if not geo_data.get("results"):
            print(f"No location found for: {city_name}", file=sys.stderr)
            return None
            
        location = geo_data["results"][0]
        lat = location["latitude"]
        lon = location["longitude"]
        
        weather_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,apparent_temperature,weather_code&timezone=auto"
        weather_response = requests.get(weather_url, timeout=10)
        
        if weather_response.status_code != 200:
            print(f"Weather API failed: {weather_response.status_code}", file=sys.stderr)
            return None
            
        weather_data = weather_response.json()
        current = weather_data.get("current", {})
        
        weather_code = current.get("weather_code", 0)
        description, emoji = get_weather_description(weather_code)
        
        weather = {
            "temp": round(current.get("temperature_2m", 0)),
            "feels_like": round(current.get("apparent_temperature", 0)),
            "humidity": current.get("relative_humidity_2m", 0),
            "description": description,
            "emoji": emoji,
            "city": location.get("name", city_name),
            "country": location.get("country", ""),
        }
        return weather
        
    except Exception as e:
        print(f"Weather API Error: {e}", file=sys.stderr)
        traceback.print_exc()
    return None


def get_weather_description(code):
    """Convert WMO weather code to description and emoji"""
    weather_codes = {
        0: ("Clear Sky", "☀️"),
        1: ("Mainly Clear", "🌤️"),
        2: ("Partly Cloudy", "⛅"),
        3: ("Overcast", "☁️"),
        45: ("Foggy", "🌫️"),
        48: ("Depositing Rime Fog", "🌫️"),
        51: ("Light Drizzle", "🌦️"),
        53: ("Moderate Drizzle", "🌦️"),
        55: ("Dense Drizzle", "🌧️"),
        61: ("Slight Rain", "🌧️"),
        63: ("Moderate Rain", "🌧️"),
        65: ("Heavy Rain", "🌧️"),
        71: ("Slight Snow", "🌨️"),
        73: ("Moderate Snow", "🌨️"),
        75: ("Heavy Snow", "❄️"),
        77: ("Snow Grains", "❄️"),
        80: ("Slight Rain Showers", "🌦️"),
        81: ("Moderate Rain Showers", "🌧️"),
        82: ("Violent Rain Showers", "⛈️"),
        85: ("Slight Snow Showers", "🌨️"),
        86: ("Heavy Snow Showers", "❄️"),
        95: ("Thunderstorm", "⛈️"),
        96: ("Thunderstorm with Hail", "⛈️"),
        99: ("Thunderstorm with Heavy Hail", "⛈️"),
    }
    return weather_codes.get(code, ("Unknown", "🌤️"))

@login_required
def home(request):
    return render(request,'home-page.html')


def send_itinerary_email(recipient_email, place, start_date, end_date, duration, budget, itinerary_days, sender_email, sender_name):
    """Send itinerary email to tripmate in background thread"""
    try:
        itinerary_html = ""
        for day in itinerary_days:
            itinerary_html += f"""
            <div style="background: #f8f9fa; border-radius: 12px; padding: 20px; margin-bottom: 20px; border-left: 4px solid #667eea;">
                <h3 style="color: #667eea; margin: 0 0 15px 0;">Day {day.get('day', '')} - {day.get('title', '')}</h3>
                <p><strong>🌅 Morning:</strong> {day.get('morning', '')}</p>
                <p><strong>☀️ Afternoon:</strong> {day.get('afternoon', '')}</p>
                <p><strong>🌙 Evening:</strong> {day.get('evening', '')}</p>
                <p><strong>🍽️ Food:</strong> {day.get('food', '')}</p>
                <p><strong>💡 Tips:</strong> {day.get('tips', '')}</p>
            </div>
            """
        
        html_message = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <style>
                body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #f0f2f5; padding: 20px; }}
                .container {{ max-width: 600px; margin: 0 auto; background: white; border-radius: 16px; overflow: hidden; box-shadow: 0 4px 20px rgba(0,0,0,0.1); }}
                .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; }}
                .header h1 {{ margin: 0; font-size: 28px; }}
                .content {{ padding: 30px; }}
                .info-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin-bottom: 25px; }}
                .info-card {{ background: #f8f9fa; padding: 15px; border-radius: 8px; }}
                .info-label {{ font-size: 12px; color: #666; text-transform: uppercase; margin-bottom: 5px; }}
                .info-value {{ font-size: 16px; font-weight: 600; color: #333; }}
                .footer {{ background: #1e293b; color: #94a3b8; padding: 20px; text-align: center; font-size: 14px; }}
                .sender-info {{ background: linear-gradient(135deg, #667eea22 0%, #764ba222 100%); padding: 15px; border-radius: 8px; margin-bottom: 20px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>✈️ PLANORA</h1>
                    <p>Your Travel Itinerary</p>
                </div>
                <div class="content">
                    <div class="sender-info">
                        <p style="margin: 0; color: #667eea;"><strong>{sender_name}</strong> ({sender_email}) has invited you to join a trip!</p>
                    </div>
                    
                    <h2 style="color: #333; margin-bottom: 20px;">Trip to {place}</h2>
                    <p style="color: #666; margin-bottom: 25px;">Here's the complete itinerary for your upcoming adventure:</p>
                    
                    <div class="info-grid">
                        <div class="info-card">
                            <div class="info-label">Duration</div>
                            <div class="info-value">{duration} days</div>
                        </div>
                        <div class="info-card">
                            <div class="info-label">Dates</div>
                            <div class="info-value">{start_date} to {end_date}</div>
                        </div>
                        <div class="info-card">
                            <div class="info-label">Budget</div>
                            <div class="info-value">{budget}</div>
                        </div>
                        <div class="info-card">
                            <div class="info-label">Destination</div>
                            <div class="info-value">{place}</div>
                        </div>
                    </div>
                    
                    <h3 style="color: #667eea; margin-bottom: 20px;">📅 Day-wise Itinerary</h3>
                    {itinerary_html}
                </div>
                <div class="footer">
                    <p>Sent by {sender_name} via Planora</p>
                    <p>© 2025 Planora Inc.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        plain_message = f"{sender_name} ({sender_email}) has invited you to a trip!\n\nTrip to {place}\nDates: {start_date} to {end_date}\nDuration: {duration} days\nBudget: {budget}"
        
        from_email_formatted = f"{sender_name} via Planora <{settings.DEFAULT_FROM_EMAIL.split('<')[-1].rstrip('>')}>"
        
        from django.core.mail import EmailMessage
        
        email = EmailMessage(
            subject=f"🌍 {sender_name} invited you! Trip to {place}",
            body=html_message,
            from_email=from_email_formatted,
            to=[recipient_email],
            headers={'Reply-To': sender_email},
        )
        email.content_subtype = 'html'
        email.send(fail_silently=False)
        print(f"✅ Email sent successfully to {recipient_email} from {sender_email}", file=sys.stderr)
    except Exception as e:
        print(f"❌ Email sending failed to {recipient_email}: {e}", file=sys.stderr)
        traceback.print_exc()


@login_required
def input(request):
    if request.method == "POST":
        place = request.POST.get("place_name") or "Unknown place"
        start_date = request.POST.get("start_date") or ""
        end_date = request.POST.get("end_date") or ""
        budget = request.POST.get("budget") or "Not specified"
        tripmate_emails_str = request.POST.get("tripmate_emails", "")

        duration = None
        try:
            if start_date and end_date:
                s = datetime.strptime(start_date, "%Y-%m-%d")
                e = datetime.strptime(end_date, "%Y-%m-%d")
                duration = (e - s).days + 1
        except Exception:
            duration = None

        weather_data = get_weather_data(place)

        prompt = f"""You are a travel planner. Create a day-wise itinerary for:
Destination: {place}
Dates: {start_date} to {end_date}
Duration: {duration if duration else 3} days
Budget: {budget}

Return ONLY valid JSON array (no markdown, no extra text). Each day object must have:
- day: number
- title: short theme for the day
- morning: morning activity description
- afternoon: afternoon activity description  
- evening: evening activity description
- food: food/restaurant recommendation
- tips: one local tip

Example format:
[
  {{"day": 1, "title": "Arrival Day", "morning": "...", "afternoon": "...", "evening": "...", "food": "...", "tips": "..."}}
]"""

        itinerary_days = []
        itinerary_text = ""

        try:
            ai_response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": prompt}],
            )
            raw_response = ai_response.choices[0].message.content
            itinerary_text = raw_response
            
            json_match = re.search(r'\[[\s\S]*\]', raw_response)
            if json_match:
                itinerary_days = json.loads(json_match.group())
            else:
                itinerary_days = json.loads(raw_response)
                
        except json.JSONDecodeError as e:
            print(f"JSON Parse Error: {e}", file=sys.stderr)
            itinerary_days = create_fallback_itinerary(duration or 3, place)
        except Exception as exc:
            print("=== GROQ API ERROR ===", file=sys.stderr)
            traceback.print_exc()
            print("=== END GROQ ERROR ===", file=sys.stderr)
            itinerary_days = create_fallback_itinerary(duration or 3, place)

        tripmate_emails = [email.strip() for email in tripmate_emails_str.split(',') if email.strip()]
        
        sender_email = ""
        sender_name = "A Planora User"
        if request.user.is_authenticated:
            sender_email = request.user.email or ""
            sender_name = request.user.get_full_name() or request.user.username or "A Planora User"
        
        if tripmate_emails and itinerary_days:
            for email in tripmate_emails:
                email_thread = threading.Thread(
                    target=send_itinerary_email,
                    args=(email, place, start_date, end_date, duration, budget, itinerary_days, sender_email, sender_name)
                )
                email_thread.start()

        context = {
            "place": place,
            "start_date": start_date,
            "end_date": end_date,
            "duration": duration,
            "budget": budget,
            "weather": weather_data,
            "itinerary": itinerary_text,
            "itinerary_days": itinerary_days,
            "tripmate_emails": tripmate_emails,
            "emails_sent": len(tripmate_emails) > 0,
        }

        return render(request, "output_page.html", context)

    return render(request, "input_page.html")


def create_fallback_itinerary(days, place):
    fallback = []
    for i in range(1, days + 1):
        fallback.append({
            "day": i,
            "title": f"Day {i} in {place}",
            "morning": "Explore local attractions and landmarks",
            "afternoon": "Visit popular tourist spots",
            "evening": "Enjoy local entertainment and nightlife",
            "food": "Try local cuisine at recommended restaurants",
            "tips": "Carry water and comfortable shoes"
        })
    return fallback






def login_page(request):
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        if not User.objects.filter(username=username).exists():
            messages.error(request, 'Invalid Username')
            return redirect('login_page')
        
        user = authenticate(username=username, password=password)
        if user is None:
            messages.error(request, 'Invalid Password')
            return redirect('login_page')
        else:
            login(request, user)
            next_url = request.GET.get('next', 'home')
            return redirect(next_url)
            
    return render(request, 'login.html')


def register_page(request):
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == "POST":
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        
        if password != confirm_password:
            messages.error(request, 'Passwords do not match')
            return redirect('register_page')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists')
            return redirect('register_page')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered')
            return redirect('register_page')
        
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name
        )
        messages.success(request, 'Account created successfully! Please login.')
        return redirect('login_page')
    
    return render(request, 'register.html')


def logout_page(request):
    logout(request)
    return redirect('login_page')


def generate_itinerary(place, start_date, end_date, duration):
    prompt = f"""
    Create a detailed day-wise travel itinerary for a trip to {place}.
    Travel Dates: {start_date} to {end_date}
    Duration: {duration} days

    Include:
    - Morning / Afternoon / Evening plans
    - Activities
    - Restaurants / food suggestions
    - Entry fees if known
    - Timings
    - Hotel suggestion for each day
    - Local tips

    Format the response as a clean JSON:
    
    [
      {{
        "day": 1,
        "title": "",
        "morning": "",
        "afternoon": "",
        "evening": "",
        "hotel": ""
      }},
      ...
    ]
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",   # BEST for itinerary generation
        messages=[{"role": "user", "content": prompt}],
        temperature=0.8
    )

    import json
    return json.loads(response.choices[0].message.content)
