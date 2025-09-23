import os.path
import smtplib # send mail using SMTP
from email.mime.text import MIMEText # create MIME objects of text type
from email.header import Header # create headers for MIME objects
import datetime as dt
from icalendar import Calendar
import pytz # python timezone
import time

# Email server configuration
ICLOUD_EMAIL = "xxx@icloud.com"
ICLOUD_APP_PASSWORD = "xxx"
SMTP_SERVER = "smtp.mail.me.com"
SMTP_PORT = 587

# calendar file and timezone configuration
ICS_FILENAME = "xxx.ics"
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
    """Load events from .ics file and expand recurring events"""
    print(f"Load events from .ics")
    local_tz = pytz.timezone(local_tz_str)
    events = []

    try:
        with open(filename, 'rb') as f:
            cal = Calendar.from_ical(f.read())
    except FileNotFoundError:
        print(f"Error: No Calendar file '{filename}")
        return []

    # 设置展开时间范围：整个学期 (2025年9月-12月)
    now = dt.datetime.now(local_tz)
    start_range = dt.date(2025, 9, 1)  # 学期开始
    end_range = dt.date(2025, 12, 31)  # 学期结束

    for component in cal.walk():
        if component.name == "VEVENT":
            summary = component.get('summary')
            dtstart = component.get('dtstart').dt
            dtend = component.get('dtend').dt
            rrule = component.get('rrule')

            # 处理时区转换
            if isinstance(dtstart, dt.datetime):
                if dtstart.tzinfo is None:
                    dtstart = local_tz.localize(dtstart)
                else:
                    dtstart = dtstart.astimezone(local_tz)
            if isinstance(dtend, dt.datetime):
                if dtend.tzinfo is None:
                    dtend = local_tz.localize(dtend)
                else:
                    dtend = dtend.astimezone(local_tz)

            # 如果没有RRULE，直接添加事件
            if not rrule:
                events.append({
                    "summary": str(summary),
                    "start": dtstart,
                    "end": dtend
                })
            else:
                # 处理重复事件
                try:
                    from dateutil.rrule import rrule as dateutil_rrule, rrulestr
                    from dateutil.parser import parse as dateutil_parse

                    # 构建RRULE字符串
                    rrule_str = f"DTSTART:{dtstart.strftime('%Y%m%dT%H%M%S')}\nRRULE:{rrule.to_ical().decode()}"

                    # 解析RRULE
                    rule = rrulestr(rrule_str, dtstart=dtstart.replace(tzinfo=None))

                    # 生成重复事件，限制在时间范围内
                    duration = dtend - dtstart
                    for occurrence in rule:
                        # 转换为本地时区
                        occurrence_local = local_tz.localize(occurrence)
                        occurrence_date = occurrence_local.date()

                        # 只添加在时间范围内的事件
                        if start_range <= occurrence_date <= end_range:
                            events.append({
                                "summary": str(summary),
                                "start": occurrence_local,
                                "end": occurrence_local + duration
                            })

                except ImportError:
                    print("Warning: dateutil not available, skipping recurring events")
                    # 如果没有dateutil，至少添加基础事件
                    events.append({
                        "summary": str(summary),
                        "start": dtstart,
                        "end": dtend
                    })
                except Exception as e:
                    print(f"Warning: Error processing RRULE for {summary}: {e}")
                    # 出错时添加基础事件
                    events.append({
                        "summary": str(summary),
                        "start": dtstart,
                        "end": dtend
                    })

    print(f"Successfully loaded {len(events)} events (including recurring)")
    return events

def main():
    print("--Script Starts--")

    # 立即测试时间获取
    local_tz = pytz.timezone(LOCAL_TIMEZONE)
    current_time = dt.datetime.now(local_tz)
    print(f"Current system time: {current_time.strftime('%Y-%m-%d %H:%M:%S %Z')}")

    all_events = load_all_events_from_ics(ICS_FILENAME, LOCAL_TIMEZONE) # 数据结构为以字典为元素的链表
    if not all_events:
        print("No events loaded, Exit!")
        return
    
    # 使用更复杂的数据结构来跟踪已发送的通知
    # 格式: {event_key: {"start_sent": bool, "end_sent": bool, "date": str}}
    sent_notifications = {} #创建一个名为 sent_notifications 的空字典,嵌套字典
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
                today = now.date()
                new_notifications = {}
                for key, value in sent_notifications.items():
                    try:
                        event_date = dt.datetime.strptime(value["date"], '%Y-%m-%d').date()
                        if event_date == today:
                            new_notifications[key] = value
                    except (ValueError, IndexError) as e:
                        print(f"Error parsing date for key {key}: {e}")
                        continue
                
                print(f"Cleaning Finished. Old {len(sent_notifications)}, # after clean:{len(new_notifications)}")
                sent_notifications = new_notifications
                last_cleanup_time = now
            
            for event in all_events:
                event_start = event['start']
                event_end = event['end']
                event_summary = event['summary']

                # 调试：输出今天的所有事件信息
                if event_start.date() == now.date():
                    print(f"\n[DEBUG] 今天的事件: {event_summary}")
                    print(f"[DEBUG] 开始时间: {event_start.strftime('%Y-%m-%d %H:%M')}")
                    print(f"[DEBUG] 结束时间: {event_end.strftime('%Y-%m-%d %H:%M')}")
                    print(f"[DEBUG] 当前时间: {now.strftime('%Y-%m-%d %H:%M')}")

                if event_start.date() != now.date():
                    continue # continue会直接跳过这一个循环

                event_date_str = event_start.strftime('%Y-%m-%d')
                event_key = f"{event_summary}-{event_date_str}-{event_start.strftime('%H:%M')}"

                if event_key not in sent_notifications:
                    sent_notifications[event_key] = {
                        "start_sent": False,
                        "end_sent": False,
                        "date": event_date_str
                    }

                # 上课时间内打开电脑
                if event_start <= now <= event_end:
                    if not sent_notifications[event_key]["start_sent"]:
                        print(f"\n[IN CLASS] Detected ongoing event: {event_summary}")

                        subject = "Focus Starts"
                        body = (f"Focus Time Starts.\n\n"
                               f"Event: {event_summary}\n"
                               f"Starts at: {event_start.strftime('%Y-%m-%d %H:%M')}\n"
                               f"Ends at: {event_end.strftime('%Y-%m-%d %H:%M')}")
                        
                        send_icloud_email(subject, body)
                        sent_notifications[event_key]["start_sent"] = True
                
                # 事件结束
                if now > event_end:
                    if sent_notifications[event_key]["start_sent"] and not sent_notifications[event_key]["end_sent"]:
                        print(f"\n[LATE END] Event already ended, sending end notification: {event_summary}")
                        
                        subject = "Focus Ends"
                        body = (f"Focus Time Ends.\n\n"
                               f"Event: {event_summary}\n"
                               f"Ended at: {event_end.strftime('%Y-%m-%d %H:%M')}")
                        
                        send_icloud_email(subject, body)
                        sent_notifications[event_key]["end_sent"] = True   
                
                    #如果一直没打开电脑
                    elif not sent_notifications[event_key]["start_sent"]:
                        sent_notifications[event_key]["start_sent"] = True
                        sent_notifications[event_key]["end_sent"] = True
                
                # 正好在结束时间 - 实时发送结束提醒
                else:
                    event_end_minute = event_end.strftime('%Y-%m-%d %H:%M')
                    current_minute = now.strftime('%Y-%m-%d %H:%M')
                    
                    if current_minute == event_end_minute and not sent_notifications[event_key]["end_sent"]:
                        print(f"\n[CLASS END] Event ending now: {event_summary}")
                        subject = "Focus Ends"
                        body = (f"Focus Time Ends.\n\n"
                               f"Event: {event_summary}\n"
                               f"Ended at: {event_end.strftime('%Y-%m-%d %H:%M')}")
                        
                        send_icloud_email(subject, body)
                        sent_notifications[event_key]["end_sent"] = True
                
            time.sleep(60)
    except KeyboardInterrupt:
        print("\n\nStop Manually!")
    except Exception as e:
        print(f"\n\nUnknown Errors: {e}")

if __name__ == "__main__":
    main()

