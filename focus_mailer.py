import os.path
import smtplib # send mail using SMTP
from email.mime.text import MIMEText # create MIME objects of text type
from email.header import Header # create headers for MIME objects
import datetime as dt
from icalendar import Calendar
import pytz # python timezone
import time

# Email server configuration
ICLOUD_EMAIL = "your-email@icloud.com"
ICLOUD_APP_PASSWORD = "your-app-specific-password"
SMTP_SERVER = "smtp.mail.me.com"
SMTP_PORT = 587

# calendar file and timezone configuration
ICS_FILENAME = "your-calendar.ics"
LOCAL_TIMEZONE = "Asia/Shanghai"

def send_icloud_email(subject, body):
    """use smtp to connect with icloud server to send the email"""
    try:
        # Create a mail object
        msg = MIMEText(body, 'plain', 'utf-8')
        msg['To'] = ICLOUD_EMAIL
        msg['From'] = ICLOUD_EMAIL
        msg['Subject'] = Header(subject, 'utf-8')

        # Connect to SMTP
        print(f"\nConnecting to SMTP Server {SMTP_SERVER}...")
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls() # start safe transmission mode

        # Login
        print(f"Using mail {ICLOUD_EMAIL} to login...")
        server.login(ICLOUD_EMAIL,ICLOUD_APP_PASSWORD)

        # Send email
        print("Sending email...")
        server.sendmail(ICLOUD_EMAIL, [ICLOUD_EMAIL], msg.as_string())

        # Close connection
        server.quit()
        print(f"Mail has been sent: subject: '{subject}'")
    except smtplib.SMTPAuthenticationError:
        print(f"\n[Error] SMTP Authentication failed!")
    except Exception as e: #捕获所有继承自 Exception 类的错误
        print(f"Unknown error raised!")

def load_all_events_from_ics(filename, local_tz_str):
    """loal events from .ics file"""
    print(f"Load events from .ics")
    local_tz = pytz.timezone(local_tz_str)
    events = []
    try:
        with open(filename, 'rb') as f: #确保在代码块执行完毕后，文件会被自动关闭，即使在处理文件时发生了错误。这可以防止文件资源泄漏。
            cal = Calendar.from_ical(f.read())
    except FileNotFoundError:
        print(f"Error: No Calendar file '{filename}")
        return []

    for component in cal.walk():
        if component.name == "VEVENT":
            summary = component.get('summary')
            dtstart = component.get('dtstart').dt
            dtend = component.get('dtend').dt

            if isinstance(dtstart, dt.datetime): #检查dtstart是不是dt.datetime的一个实例
                dtstart = dtstart.astimezone(local_tz)
            if isinstance(dtend, dt.datetime):
                dtend = dtend.astimezone(local_tz)

            events.append({
                "summary": str(summary),
                "start": dtstart,
                "end": dtend
            })

    print(f"Successfully loaded {len(events)} events")
    return events

def main():
    print("--Script Starts--")

    all_events = load_all_events_from_ics(ICS_FILENAME, LOCAL_TIMEZONE)
    if not all_events:
        print("No events loaded, Exit!")
        return

    sent_notifications = set() #创建一个名为 sent_notifications 的空集合
    print("\n---Start Monitoring Events Every one minute---")
    local_tz = pytz.timezone(LOCAL_TIMEZONE)
    last_cleanup_time = dt.datetime.now(local_tz)
    try:
        while True:

            now = dt.datetime.now(local_tz)
            current_minute = now.strftime('%Y-%m-%d %H:%M')

            """%Y:四位数的年份(例如:2025)。
            %m:两位数的月份(01 到 12)。
            %d:两位数的日期(01 到 31)。
            %H:24小时制的小时(00 到 23)。
            %M两位数的分钟(00 到 59)。"""
            print(f"\rCurent Time:{current_minute}, Checking...", end="") #end="" 告诉 print 函数，在输出内容后不要自动换行，这与 \r 配合使用，可以实现动态更新同一行内容的效果。
            # Clean_up Mechanism Every Day
            if (now - last_cleanup_time).total_seconds() >= 86400:
                print(f"\n--- Every Day Clean, Current Time:{now.strftime('%Y-%m-%d %H:%M')}---")

                recent_notifications = set()
                for key in sent_notifications:
                    try:
                        timestamp_str = key[-16:] #从记录字符串的末尾提取出16个字符，正好就是 YYYY-MM-DD HH:MM 格式的时间字符串
                        event_time = dt.datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M').replace(tzinfo=local_tz)
                        if (now - event_time).total_seconds() <= 86400:
                            recent_notifications.add(key)
                    except (ValueError, IndexError):
                        recent_notifications.add(key)

                print(f"Cleaning Finished. Old {len(sent_notifications)}, # after clean:{len(recent_notifications)}")
                sent_notifications = recent_notifications
                last_cleanup_time = now

            for event in all_events:
                event_start_minute = event['start'].strftime('%Y-%m-%d %H:%M')
                event_end_minute = event['end'].strftime('%Y-%m-%d %H:%M')
                event_summary = event['summary']

                start_key = f"{event_summary}-start-{event_start_minute}"
                if current_minute == event_start_minute and start_key not in sent_notifications:
                    print(f"Event starts Detected: {event_summary}")
                    subject = "Focus Starts" # Key Subject!!!
                    body = f"Focus Time Starts. \n\nEvent: {event_summary}\nStarts at: {event_start_minute}" # Key Messages!!!
                    send_icloud_email(subject,body)
                    sent_notifications.add(start_key)

                end_key = f"{event_summary}-end-{event_end_minute}"
                if current_minute == event_end_minute and end_key not in sent_notifications:
                    print(f"\nEvent Ends: {event_summary}")
                    subject = "Focus Ends"
                    body = f"Focus Time Ends. \n\nEvent: {event_summary}\nEnds at: {event_end_minute}"
                    send_icloud_email(subject, body)
                    sent_notifications.add(end_key)

            time.sleep(60)
    except KeyboardInterrupt:
        print("\n\nStop Manually!")
    except Exception as e:
        print(f"\n\nUnknown Errors: {e}")

if __name__ == "__main__":
    main()