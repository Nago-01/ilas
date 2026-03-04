from typing import Any

import httpx

from app.core.config import get_config


class EmailService:
    def __init__(self):
        self.config = get_config()
        self.api_key = self.config.resend_api_key
        self.from_email = self.config.email_from
    
    def _get_base_styles(self) -> str:
        return """
        <style>
            body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 0; padding: 0; background-color: #f9fafb; }
            .container { max-width: 600px; margin: 0 auto; background-color: #ffffff; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1); }
            .header { background-color: #0d9488; color: #ffffff; padding: 30px 40px; text-align: center; }
            .brand { font-size: 28px; font-weight: 700; letter-spacing: 2px; margin: 0; }
            .subtitle { font-size: 12px; opacity: 0.9; margin-top: 5px; letter-spacing: 1px; }
            .content { padding: 40px; }
            .greeting { font-size: 18px; color: #1f2937; margin-bottom: 20px; }
            .intro-name { font-weight: 600; color: #0d9488; }
            .message-box { background-color: #f0fdfa; border-left: 4px solid #0d9488; padding: 20px; margin: 25px 0; border-radius: 0 8px 8px 0; }
            .message-box p { margin: 0 0 10px 0; color: #374151; line-height: 1.6; }
            .message-box p:last-child { margin-bottom: 0; }
            .stats-box { background-color: #f9fafb; border: 1px solid #e5e7eb; border-radius: 8px; padding: 25px; margin: 25px 0; }
            .stats-title { font-size: 16px; font-weight: 600; color: #1f2937; margin: 0 0 15px 0; text-transform: uppercase; letter-spacing: 1px; }
            .stat-row { display: flex; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid #e5e7eb; }
            .stat-row:last-child { border-bottom: none; }
            .stat-label { color: #6b7280; }
            .stat-value { font-weight: 600; color: #0d9488; }
            .progress-bar { background-color: #e5e7eb; border-radius: 10px; height: 8px; margin-top: 5px; overflow: hidden; }
            .progress-fill { background-color: #0d9488; height: 100%; border-radius: 10px; }
            .closing { color: #374151; line-height: 1.6; margin: 25px 0; }
            .button { display: inline-block; background-color: #0d9488; color: #ffffff; padding: 14px 32px; text-decoration: none; border-radius: 8px; font-weight: 600; margin: 20px 0; }
            .footer { padding: 30px 40px; border-top: 1px solid #e5e7eb; background-color: #f9fafb; }
            .signature { color: #374151; line-height: 1.8; }
            .signature-name { font-weight: 600; color: #0d9488; }
        </style>
        """
    
    def _get_header(self, title: str) -> str:
        return f"""
        <div class="header">
            <h1 class="brand">ILAS</h1>
            <p class="subtitle">Intelligent Learning Accountability System</p>
        </div>
        <div style="background-color: #134e4a; color: #ffffff; padding: 15px 40px; text-align: center;">
            <h2 style="margin: 0; font-size: 20px; font-weight: 600;">{title}</h2>
        </div>
        """
    
    def _get_footer(self) -> str:
        return """
        <div class="footer">
            <p class="signature">
                Best regards,<br>
                <span class="signature-name">Nago</span><br>
                For: ILAS Team
            </p>
        </div>
        """
    
    async def send_checkin_email(
        self,
        to_email: str,
        user_name: str,
        week_number: int,
        questions: list[str],
    ) -> bool:
        if not self.api_key:
            print(f"[DEV] Would send check-in email to {to_email} for week {week_number}")
            return True
        
        questions_html = "<ol style='color: #374151; line-height: 1.8;'>" + "".join(f"<li style='margin-bottom: 10px;'>{q}</li>" for q in questions) + "</ol>"
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>{self._get_base_styles()}</head>
        <body>
            <div class="container">
                {self._get_header(f"WEEK {week_number} CHECK-IN")}
                <div class="content">
                    <p class="greeting">Hello {user_name},</p>
                    
                    <p style="color: #374151; line-height: 1.6;">
                        This is <span class="intro-name">Nago from ILAS</span>.
                    </p>
                    
                    <p style="color: #374151; line-height: 1.6;">
                        It's time for your weekly learning check-in. Taking a few moments to reflect on your progress helps reinforce what you've learned and keeps you on track.
                    </p>
                    
                    <div class="message-box">
                        <p><strong>Please reflect on the following questions:</strong></p>
                        {questions_html}
                    </div>
                    
                    <p style="color: #374151; line-height: 1.6;">
                        Your honest reflections help us personalize your learning journey.
                    </p>
                    
                    <a href="http://localhost:5173/checkin" class="button">Complete Check-in</a>
                </div>
                {self._get_footer()}
            </div>
        </body>
        </html>
        """
        
        return await self._send_email(to_email, f"ILAS - Week {week_number} Check-in", html_content)
    
    async def send_weekly_summary(
        self,
        to_email: str,
        user_name: str,
        week_number: int,
        summary: dict[str, Any],
        message: dict[str, str],
    ) -> bool:
        if not self.api_key:
            print(f"[DEV] Would send weekly summary to {to_email}")
            return True
        
        completion = summary.get("completion_rate", 0)
        total_hours = summary.get("total_actual_hours", 0)
        days_active = summary.get("days_active", 0)
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>{self._get_base_styles()}</head>
        <body>
            <div class="container">
                {self._get_header("YOUR WEEKLY PROGRESS REPORT")}
                <div class="content">
                    <p class="greeting">Hello {user_name},</p>
                    
                    <p style="color: #374151; line-height: 1.6;">
                        This is <span class="intro-name">Nago from ILAS</span>.
                    </p>
                    
                    <div class="message-box">
                        <p>{message.get('opening', "I hope you're doing well.")}</p>
                        <p>{message.get('body', '')}</p>
                        <p><strong>{message.get('closing', '')}</strong></p>
                    </div>
                    
                    <div class="stats-box">
                        <p class="stats-title">This Week's Stats</p>
                        <div class="stat-row">
                            <span class="stat-label">Completion Rate</span>
                            <span class="stat-value">{completion:.0f}%</span>
                        </div>
                        <div class="progress-bar">
                            <div class="progress-fill" style="width: {min(completion, 100)}%;"></div>
                        </div>
                        <div class="stat-row" style="margin-top: 15px;">
                            <span class="stat-label">Hours Logged</span>
                            <span class="stat-value">{total_hours:.1f} hours</span>
                        </div>
                        <div class="stat-row">
                            <span class="stat-label">Days Active</span>
                            <span class="stat-value">{days_active} days</span>
                        </div>
                    </div>
                    
                    <p class="closing">
                        Log in to view your updated plan for next week. Remember, every step forward counts!
                    </p>
                    
                    <a href="http://localhost:5173/dashboard" class="button">View Dashboard</a>
                </div>
                {self._get_footer()}
            </div>
        </body>
        </html>
        """
        
        return await self._send_email(to_email, f"ILAS - Your Week {week_number} Progress Report", html_content)
    
    async def send_welcome_email(
        self,
        to_email: str,
        user_name: str,
        plan_summary: dict[str, Any],
    ) -> bool:
        if not self.api_key:
            print(f"[DEV] Would send welcome email to {to_email}")
            return True
        
        skills = ", ".join(plan_summary.get("skills_to_learn", ["Your selected skills"]))
        weekly_hours = plan_summary.get("total_weekly_hours", 7.5)
        daily_hours = plan_summary.get("daily_hours", 1.5)
        learning_days = ", ".join(plan_summary.get("learning_days", []))
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>{self._get_base_styles()}</head>
        <body>
            <div class="container">
                {self._get_header("WELCOME TO ILAS!")}
                <div class="content">
                    <p class="greeting">Hello {user_name},</p>
                    
                    <p style="color: #374151; line-height: 1.6;">
                        This is <span class="intro-name">Nago from ILAS</span>.
                    </p>
                    
                    <p style="color: #374151; line-height: 1.6;">
                        I'm excited to join you on your learning journey! Together, we'll build sustainable habits that work for your lifestyle, not against it.
                    </p>
                    
                    <div class="stats-box">
                        <p class="stats-title">Your Learning Plan</p>
                        <div class="stat-row">
                            <span class="stat-label">Skills</span>
                            <span class="stat-value">{skills}</span>
                        </div>
                        <div class="stat-row">
                            <span class="stat-label">Weekly Hours</span>
                            <span class="stat-value">{weekly_hours} hours</span>
                        </div>
                        <div class="stat-row">
                            <span class="stat-label">Daily Target</span>
                            <span class="stat-value">{daily_hours} hours</span>
                        </div>
                        <div class="stat-row">
                            <span class="stat-label">Learning Days</span>
                            <span class="stat-value">{learning_days}</span>
                        </div>
                    </div>
                    
                    <div class="message-box">
                        <p><strong>Remember:</strong> Consistency beats intensity. Small steps lead to big results. Start where you are, use what you have, and do what you can.</p>
                    </div>
                    
                    <p style="color: #374151; line-height: 1.6;">
                        You'll receive your first check-in reminder on Sunday evening. Until then, happy learning!
                    </p>
                    
                    <a href="http://localhost:5173/dashboard" class="button">Start Learning</a>
                </div>
                {self._get_footer()}
            </div>
        </body>
        </html>
        """
        
        return await self._send_email(to_email, "Welcome to ILAS - Your Learning Plan", html_content)
    
    async def _send_email(self, to: str, subject: str, html: str) -> bool:
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.resend.com/emails",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "from": self.from_email,
                        "to": [to],
                        "subject": subject,
                        "html": html,
                    },
                )
                if response.status_code == 200:
                    print(f"[EMAIL] Successfully sent to {to}: {subject}")
                    return True
                else:
                    print(f"[EMAIL] Failed to send to {to}: {response.status_code} - {response.text}")
                    return False
        except Exception as e:
            print(f"Failed to send email: {e}")
            return False


email_service = EmailService()
