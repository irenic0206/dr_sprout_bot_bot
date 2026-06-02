# DR. SPROUT — FIXED VERSION 🌱

import asyncio
import discord
from discord.ext import commands
from discord import app_commands, ui
import sqlite3
import json
import getpass
import os
import random
import re
from datetime import datetime, timedelta, timezone
import zoneinfo
from pathlib import Path

TOKEN = os.getenv("DISCORD_BOT_TOKEN")
WELCOME_CHANNEL_NAME = "welcome"
CLOCK_IN_CHANNEL_NAME = "🌱clock-in"
PROGRESS_CHANNEL_NAME = "🔋progress-board"
CLOCK_OUT_CHANNEL_NAME = "👑clock-out"
PLANT_TOGETHER_CHANNEL_NAME = "🌳plant-together"

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

USER_ONLY_MENTIONS = discord.AllowedMentions(
    everyone=False,
    roles=False,
    users=True,
    replied_user=False
)

bot = commands.Bot(
    command_prefix="!",
    intents=intents,
    allowed_mentions=USER_ONLY_MENTIONS
)

GREEN = discord.Color.from_rgb(87, 242, 135)
RED = discord.Color.from_rgb(237, 66, 69)
ORANGE = discord.Color.from_rgb(255, 165, 0)

LUMIGOLD = "<:lumigold:1509536814224904202>"

COFFEE_HANGOUT_CHANNEL_NAME = "☕hangout"
LAB_RULES_CHANNEL_NAME = "📜lab-rules"
LAB_OVERVIEW_CHANNEL_NAME = "🌻lab-overview"
ROLE_CHANNEL_NAME = "👤role"
VERIFICATION_CHANNEL_NAME = "✅verification"
GETTING_STARTED_CHANNEL_NAME = "❓new-user"
NEW_USER_CHANNEL_NAME = "❓new-user"
INTRO_CHANNEL_NAME = "🤝intro"
MART_INSTRUCTIONS_CHANNEL_NAME = "🛠️mart-instructions"
SHOP_INVENTORY_CHANNEL_NAME = "🛒shop-inventory"
SHOP_CHANNEL_NAME = "🛍️shop"
BAG_CHANNEL_NAME = "🎒bag"
HOST_ROOM_CHANNEL_NAME = "🦚host-room"
IDEA_BOX_CHANNEL_NAME = "📮idea-box"

OPEN_CHAT_CHANNELS = {COFFEE_HANGOUT_CHANNEL_NAME}
STAFF_ROLE_NAME = "Staff"

HASHTAG_PATTERN = re.compile(r"(?:^|\s)(#\S+|<#[0-9]+>)")

RULES_REACTION_EMOJIS = [
    "🌱", "🌿", "🍃", "🌸", "🌺", "🌻", "🌼", "🌷", "🪴", "🌵",
    "🌲", "🌳", "🍀", "☘️", "🌾", "⭐", "💚", "🌞", "💐", "🌹"
]

RULES_MESSAGE_ID = None

OVERVIEW_REACTION_EMOJIS = [
    "🦋", "🌱", "🍄", "🌿", "☘️", "🌻", "🌳", "🍃", "🌷", "🌸",
    "🌼", "🌙", "⭐", "🌈", "🐸"
]

TEST_USERNAMES = set()

def can_bypass_daily_limit(user):
    return user.name in TEST_USERNAMES

# ---------------- DATABASE ----------------

DB_PATH = Path(__file__).with_name("dr_sprout.db")

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    tasks TEXT,
    streak INTEGER DEFAULT 0,
    lumigold INTEGER DEFAULT 0,
    last_clockin TEXT,
    last_clockout TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS role_reactions (
    message_id INTEGER,
    emoji TEXT,
    role_id INTEGER,
    PRIMARY KEY (message_id, emoji)
)
""")

cursor.execute("PRAGMA table_info(users)")
existing_columns = {row[1] for row in cursor.fetchall()}

required_columns = {
    "tasks": "TEXT",
    "streak": "INTEGER DEFAULT 0",
    "lumigold": "INTEGER DEFAULT 0",
    "last_clockin": "TEXT",
    "last_clockout": "TEXT",
    "timezone": "TEXT DEFAULT 'Asia/Kolkata'",
    "rest_day_passes": "INTEGER DEFAULT 0",
    "rest_day_date": "TEXT",
}

for column_name, column_type in required_columns.items():
    if column_name not in existing_columns:
        cursor.execute(f"ALTER TABLE users ADD COLUMN {column_name} {column_type}")

conn.commit()

cursor.execute("""
CREATE TABLE IF NOT EXISTS persistent_views (
    message_id INTEGER PRIMARY KEY,
    view_type TEXT NOT NULL
)
""")
conn.commit()

cursor.execute("""
CREATE TABLE IF NOT EXISTS purchased_roles (
    user_id INTEGER,
    role_name TEXT,
    PRIMARY KEY (user_id, role_name)
)
""")
conn.commit()

CANONICAL_COLORS = ["Water Spirit Blue", "Plum Blossom Pink", "Lily White", "Pumpkin Orange", "Rose Red", "Wisteria Purple", "Banana Yellow"]
cursor.execute("SELECT user_id, role_name FROM purchased_roles")
seen = set()
for uid, rname in cursor.fetchall():
    canonical = None
    for cn in CANONICAL_COLORS:
        if cn.lower() == rname.lower():
            canonical = cn
            break
    if canonical:
        seen.add((uid, canonical))
conn.commit()

cursor.execute("DELETE FROM purchased_roles")
for uid, canonical in seen:
    cursor.execute("INSERT INTO purchased_roles VALUES (?, ?)", (uid, canonical))
conn.commit()

COMMON_TIMEZONES = [
    "Pacific/Midway", "Pacific/Honolulu", "America/Anchorage",
    "America/Los_Angeles", "America/Denver", "America/Chicago",
    "America/New_York", "America/Caracas", "America/Santiago",
    "America/Sao_Paulo", "Atlantic/Azores", "Europe/London",
    "Europe/Berlin", "Europe/Paris", "Europe/Moscow",
    "Asia/Dubai", "Asia/Karachi", "Asia/Kolkata",
    "Asia/Dhaka", "Asia/Bangkok", "Asia/Shanghai",
    "Asia/Tokyo", "Asia/Seoul",     "Australia/Sydney",
]

ALL_TIMEZONES = sorted(zoneinfo.available_timezones())

REGION_TIMEZONES = {
    "Americas": {
        "emoji": "🌎",
        "zones": [
            "America/New_York", "America/Chicago", "America/Denver",
            "America/Los_Angeles", "America/Anchorage", "Pacific/Honolulu",
            "America/Phoenix", "America/Toronto", "America/Vancouver",
            "America/Mexico_City", "America/Santiago", "America/Sao_Paulo",
            "America/Buenos_Aires", "America/Bogota", "America/Lima",
            "America/Caracas", "America/Halifax", "America/St_Johns",
            "America/Edmonton", "America/Winnipeg",
        ]
    },
    "Europe": {
        "emoji": "🌍",
        "zones": [
            "Europe/London", "Europe/Paris", "Europe/Berlin",
            "Europe/Madrid", "Europe/Rome", "Europe/Amsterdam",
            "Europe/Brussels", "Europe/Vienna", "Europe/Stockholm",
            "Europe/Oslo", "Europe/Copenhagen", "Europe/Warsaw",
            "Europe/Prague", "Europe/Budapest", "Europe/Athens",
            "Europe/Istanbul", "Europe/Moscow", "Europe/Helsinki",
            "Europe/Dublin", "Europe/Lisbon", "Europe/Zurich",
        ]
    },
    "Asia": {
        "emoji": "🌏",
        "zones": [
            "Asia/Dubai", "Asia/Karachi", "Asia/Kolkata",
            "Asia/Dhaka", "Asia/Bangkok", "Asia/Singapore",
            "Asia/Shanghai", "Asia/Hong_Kong", "Asia/Tokyo",
            "Asia/Seoul", "Asia/Taipei", "Asia/Kuala_Lumpur",
            "Asia/Jakarta", "Asia/Manila", "Asia/Ho_Chi_Minh",
            "Asia/Riyadh", "Asia/Tehran", "Asia/Baghdad",
            "Asia/Yangon", "Asia/Kathmandu",
        ]
    },
    "Africa": {
        "emoji": "🌍",
        "zones": [
            "Africa/Cairo", "Africa/Casablanca", "Africa/Johannesburg",
            "Africa/Lagos", "Africa/Nairobi", "Africa/Accra",
            "Africa/Algiers", "Africa/Tunis", "Africa/Khartoum",
            "Africa/Addis_Ababa", "Africa/Dar_es_Salaam", "Africa/Kampala",
            "Africa/Lusaka", "Africa/Maputo", "Africa/Windhoek",
        ]
    },
    "Oceania": {
        "emoji": "🌏",
        "zones": [
            "Australia/Sydney", "Australia/Melbourne", "Australia/Brisbane",
            "Australia/Perth", "Australia/Adelaide", "Australia/Darwin",
            "Australia/Hobart", "Pacific/Auckland", "Pacific/Fiji",
            "Pacific/Guam", "Pacific/Port_Moresby", "Pacific/Noumea",
            "Pacific/Suva", "Pacific/Tarawa",
        ]
    },
}

def user_tz(user_id):
    cursor.execute("SELECT timezone FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    if row and row[0]:
        try:
            return zoneinfo.ZoneInfo(row[0])
        except (zoneinfo.ZoneInfoNotFoundError, TypeError):
            pass
    return zoneinfo.ZoneInfo("Asia/Kolkata")

def progress_embed_for(user, tasks, guild=None, tz=None):

    done = completed_count(tasks)
    total = len(tasks)
    clock_out_channel = channel_mention(guild, CLOCK_OUT_CHANNEL_NAME)

    return discord.Embed(
        title=f"🌱 {user.display_name}'s Progress",
        description=(
            f"({done}/{total}) tasks completed\n\n"
            f"{build_task_text(tasks)}\n"
            f"⏰ clock out within {time_remaining(tz)} in {clock_out_channel} to maintain your streak!\n\n"
            f"*{random.choice(quotes)}*"
        ),
        color=GREEN
    )

def clockout_success_embed(done, total, streak, reward, guild=None, tz=None):

    if done == 0:
        mood = "🔴 Keep fighting!"
        color = RED
    elif done == total:
        mood = "🟢 I'm so proud of you!"
        color = GREEN
    else:
        mood = "🟠 There you go!"
        color = ORANGE

    hangout_text = ""
    if guild:
        hangout_channel = channel_mention(guild, COFFEE_HANGOUT_CHANNEL_NAME)
        hangout_text = (
            f"\n\n-----------------------------\n"
            f"after a long day's work, why not have a chat with other researchers in {hangout_channel} :)"
        )

    return discord.Embed(
        description=(
            f"{mood} ({done}/{total} tasks)\n\n"
            f"you received {reward}{LUMIGOLD} for clocking out!\n"
            f"you are on a {streak}-day streak!!\n"
            f"clock in again after {next_clockin(tz)} to maintain your streak!"
            f"{hangout_text}"
        ),
        color=color
    )

async def notify_user(user, embed):

    try:
        await user.send(embed=embed)
        return True
    except discord.Forbidden:
        return False

async def send_progress_panel(interaction, tasks):

    await interaction.channel.send(
        content=interaction.user.mention,
        embed=progress_embed_for(interaction.user, tasks, interaction.guild),
        allowed_mentions=USER_ONLY_MENTIONS,
        silent=True
    )

    await interaction.delete_original_response()

# ---------------- READY ----------------

@bot.event
async def on_ready():

    print(f"Logged in as {bot.user}")

    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} commands")
    except Exception as e:
        print(e)

    bot.loop.create_task(check_long_sessions())

    cursor.execute("SELECT message_id, view_type FROM persistent_views")
    for msg_id, view_type in cursor.fetchall():
        if view_type == "verification_goals":
            view = discord.ui.View(timeout=None)
            for emoji, label in GOAL_OPTIONS:
                view.add_item(GoalButton(emoji, label))
            bot.add_view(view, message_id=msg_id)
            persistent_views_store.append(view)
        elif view_type == "verification_verify":
            view = discord.ui.View(timeout=None)
            view.add_item(VerifyButton())
            bot.add_view(view, message_id=msg_id)
            persistent_views_store.append(view)
    print(f"Registered {len(persistent_views_store)} persistent views")

# ---------------- WELCOME ----------------

@bot.event
async def on_member_join(member):

    channel = discord.utils.get(
        member.guild.text_channels,
        name=WELCOME_CHANNEL_NAME
    )

    if not channel:
        return

    message = (
        f"{random.choice(plant_openings)}\n"
        f"{random.choice(plant_languages)}\n\n"
        f"Welcome {member.mention}! 🌱\n"
        f"{random.choice(welcome_messages)}\n\n"
        f"📜 **Next step:** Head over to {channel_mention(member.guild, LAB_RULES_CHANNEL_NAME)} to read the lab rules."
    )

    await channel.send(message)

# ---------------- CLOCK IN ----------------

@bot.tree.command(name="work")
@app_commands.describe(tasks="Separate tasks using commas")
async def work(interaction: discord.Interaction, tasks: str):

    if channel_name(interaction.channel) != CLOCK_IN_CHANNEL_NAME:

        await interaction.response.send_message(
            embed=invalid_embed(
                f"This command only works in {channel_mention(interaction.guild, CLOCK_IN_CHANNEL_NAME)}"
            ),
            ephemeral=True
        )
        return

    await interaction.response.defer(ephemeral=True)

    create_user(interaction.user.id)

    user = get_user(interaction.user.id)
    tz = user_tz(interaction.user.id)

    if same_cycle(user[4], tz) and not can_bypass_daily_limit(interaction.user):

        await interaction.followup.send(
            embed=invalid_embed(
                "You already clocked in today."
            ),
            ephemeral=True
        )
        return

    task_list = [t.strip() for t in tasks.split(",") if t.strip()]

    if not task_list:

        await interaction.followup.send(
            embed=invalid_embed(
                "Please enter valid tasks."
            ),
            ephemeral=True
        )
        return

    if any(has_forbidden_hashtag(task) for task in task_list):

        await interaction.followup.send(
            embed=hashtag_invalid_embed(),
            ephemeral=True
        )
        return

    formatted = []

    for task in task_list:
        formatted.append({
            "text": task,
            "completed": False
        })

    save_tasks(interaction.user.id, formatted)

    cursor.execute(
        "UPDATE users SET last_clockin=? WHERE user_id=?",
        (datetime.now(timezone.utc).isoformat(), interaction.user.id)
    )

    conn.commit()

    progress_channel_mention = channel_mention(interaction.guild, PROGRESS_CHANNEL_NAME)
    clock_out_channel_mention = channel_mention(interaction.guild, CLOCK_OUT_CHANNEL_NAME)
    plant_together_channel_mention = channel_mention(interaction.guild, PLANT_TOGETHER_CHANNEL_NAME)

    embed = discord.Embed(
        description=(
            f"{random.choice(openings)}\n"
            f"you have successfully clocked in!\n\n"
            f"what I need to do today:\n"
            f"{build_task_text(formatted)}\n"
            f"**reminders**\n"
            f"• track your progress in {progress_channel_mention} while completing your tasks!\n"
            f"• clock out within {time_remaining(tz)} to maintain your streak in {clock_out_channel_mention}\n"
            f"• try hosting or joining a plant together room in {plant_together_channel_mention}\n\n"
            f"*{random.choice(quotes)}*\n\n"
            f"**notes from staff**\n"
            f"have a nice day 💚"
        ),
        color=GREEN
    )

    await interaction.channel.send(
        content=interaction.user.mention,
        embed=embed,
        allowed_mentions=USER_ONLY_MENTIONS,
        silent=True
    )

    if interaction.guild:
        progress_channel = find_named_channel(interaction.guild, PROGRESS_CHANNEL_NAME)

        if progress_channel:
            await progress_channel.send(
                content=interaction.user.mention,
                embed=progress_embed_for(interaction.user, formatted, interaction.guild, tz),
                allowed_mentions=USER_ONLY_MENTIONS,
                silent=True
            )

    await interaction.delete_original_response()

# ---------------- PROGRESS ----------------

async def progress_embed(interaction, tasks):
    await send_progress_panel(interaction, tasks)

@bot.tree.command(name="task_list")
async def task_list(interaction: discord.Interaction):

    if channel_name(interaction.channel) != PROGRESS_CHANNEL_NAME:

        await interaction.response.send_message(
            embed=invalid_embed(
                f"This command only works in {channel_mention(interaction.guild, PROGRESS_CHANNEL_NAME)}"
            ),
            ephemeral=True
        )
        return

    await interaction.response.defer(ephemeral=True)

    tasks = load_tasks(interaction.user.id)

    if not tasks:

        await interaction.followup.send(
            embed=invalid_embed(
                "Clock in first."
            ),
            ephemeral=True
        )
        return

    await progress_embed(interaction, tasks)

@bot.tree.command(name="task_mark")
@app_commands.describe(numbers="Example: 1, 2")
async def task_mark(interaction: discord.Interaction, numbers: str):

    if channel_name(interaction.channel) != PROGRESS_CHANNEL_NAME:

        await interaction.response.send_message(
            embed=invalid_embed(
                f"This command only works in {channel_mention(interaction.guild, PROGRESS_CHANNEL_NAME)}"
            ),
            ephemeral=True
        )
        return

    if has_forbidden_hashtag(numbers):

        await interaction.response.send_message(
            embed=hashtag_invalid_embed(),
            ephemeral=True
        )
        return

    await interaction.response.defer(ephemeral=True)

    tasks = load_tasks(interaction.user.id)

    if not tasks:

        await interaction.followup.send(
            embed=invalid_embed(
                "Clock in first."
            ),
            ephemeral=True
        )
        return

    try:
        indexes = [int(x.strip()) for x in numbers.split(",")]
    except ValueError:

        await interaction.followup.send(
            embed=invalid_embed(
                "Use format like: 1, 2"
            ),
            ephemeral=True
        )
        return

    if not indexes or any(number < 1 or number > len(tasks) for number in indexes):

        await interaction.followup.send(
            embed=invalid_embed(
                f"Choose task numbers from 1 to {len(tasks)}."
            ),
            ephemeral=True
        )
        return

    for number in indexes:

        tasks[number - 1]["completed"] = True

    save_tasks(interaction.user.id, tasks)

    await progress_embed(interaction, tasks)

@bot.tree.command(name="task_unmark")
@app_commands.describe(numbers="Example: 1, 2")
async def task_unmark(interaction: discord.Interaction, numbers: str):

    if channel_name(interaction.channel) != PROGRESS_CHANNEL_NAME:

        await interaction.response.send_message(
            embed=invalid_embed(
                f"This command only works in {channel_mention(interaction.guild, PROGRESS_CHANNEL_NAME)}"
            ),
            ephemeral=True
        )
        return

    if has_forbidden_hashtag(numbers):

        await interaction.response.send_message(
            embed=hashtag_invalid_embed(),
            ephemeral=True
        )
        return

    await interaction.response.defer(ephemeral=True)

    tasks = load_tasks(interaction.user.id)

    if not tasks:

        await interaction.followup.send(
            embed=invalid_embed(
                "Clock in first."
            ),
            ephemeral=True
        )
        return

    try:
        indexes = [int(x.strip()) for x in numbers.split(",")]
    except ValueError:

        await interaction.followup.send(
            embed=invalid_embed(
                "Use format like: 1, 2"
            ),
            ephemeral=True
        )
        return

    if not indexes or any(number < 1 or number > len(tasks) for number in indexes):

        await interaction.followup.send(
            embed=invalid_embed(
                f"Choose task numbers from 1 to {len(tasks)}."
            ),
            ephemeral=True
        )
        return

    for number in indexes:

        tasks[number - 1]["completed"] = False

    save_tasks(interaction.user.id, tasks)

    await progress_embed(interaction, tasks)

# ---------------- CLOCK OUT ----------------

@bot.tree.command(name="done")
@app_commands.describe(screenshot="Upload your study screenshot")
async def done(interaction: discord.Interaction, screenshot: discord.Attachment):

    if channel_name(interaction.channel) != CLOCK_OUT_CHANNEL_NAME:

        await interaction.response.send_message(
            embed=invalid_embed(
                f"This command only works in {channel_mention(interaction.guild, CLOCK_OUT_CHANNEL_NAME)}"
            ),
            ephemeral=True
        )
        return

    await interaction.response.defer()

    create_user(interaction.user.id)

    user = get_user(interaction.user.id)
    tz = user_tz(interaction.user.id)

    if not same_cycle(user[4], tz):

        await interaction.followup.send(
            embed=invalid_embed(
                "You need to clock in first."
            ),
            ephemeral=True
        )
        return

    if same_cycle(user[5], tz) and not can_bypass_daily_limit(interaction.user):

        await interaction.followup.send(
            embed=invalid_embed(
                "You already clocked out today."
            ),
            ephemeral=True
        )
        return

    tasks = load_tasks(interaction.user.id)

    done = completed_count(tasks)
    total = len(tasks)
    streak = user[2] + 1
    reward = 7

    if done == total:
        reward += 2

    cursor.execute(
        "UPDATE users SET streak=?, lumigold=lumigold+?, last_clockout=? WHERE user_id=?",
        (
            streak,
            reward,
            datetime.now(timezone.utc).isoformat(),
            interaction.user.id
        )
    )

    conn.commit()

    embed = clockout_success_embed(done, total, streak, reward, interaction.guild, tz)

    if screenshot.content_type and screenshot.content_type.startswith("image/"):
        embed.set_image(url=screenshot.url)

    await interaction.channel.send(
        content=interaction.user.mention,
        embed=embed,
        allowed_mentions=USER_ONLY_MENTIONS,
        silent=True
    )

    if user[4]:
        try:
            clock_in_time = datetime.fromisoformat(user[4])
            clock_in_time = clock_in_time.replace(tzinfo=timezone.utc).astimezone(tz)
            elapsed = datetime.now(tz) - clock_in_time
            hours_elapsed = int(elapsed.total_seconds() // 3600)
            if hours_elapsed >= 6:
                clock_out_mention = channel_mention(interaction.guild, CLOCK_OUT_CHANNEL_NAME)
                next_clockin_time = next_clockin(tz)
                elapsed_msg = (
                    f"it has been {hours_elapsed} hours since you clocked in! "
                    f"how are your tasks going?\n\n"
                    f"don't forget to clock out using today's forest image in "
                    f"{clock_out_mention} within the next {time_remaining(tz)} "
                    f"(before {next_clockin_time}) to keep your streak going!"
                )
                await interaction.channel.send(
                    content=interaction.user.mention,
                    embed=discord.Embed(description=elapsed_msg, color=GREEN),
                    allowed_mentions=USER_ONLY_MENTIONS,
                    silent=True
                )
        except ValueError:
            pass

# ---------------- TIMEZONE ----------------

async def timezone_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    filtered = [tz for tz in ALL_TIMEZONES if current.lower() in tz.lower()]
    return [app_commands.Choice(name=tz, value=tz) for tz in filtered[:25]]

@bot.tree.command(name="timezone")
@app_commands.describe(timezone="Your timezone (e.g. America/New_York, Asia/Kolkata)")
@app_commands.autocomplete(timezone=timezone_autocomplete)
async def set_timezone(interaction: discord.Interaction, timezone: str):

    await interaction.response.defer(ephemeral=True)
    create_user(interaction.user.id)

    try:
        zoneinfo.ZoneInfo(timezone)
    except (zoneinfo.ZoneInfoNotFoundError, TypeError):
        await interaction.followup.send(
            embed=invalid_embed(f"Invalid timezone: {timezone}"),
            ephemeral=True
        )
        return

    cursor.execute("UPDATE users SET timezone=? WHERE user_id=?", (timezone, interaction.user.id))
    conn.commit()

    await interaction.followup.send(
        embed=discord.Embed(
            description=f"✅ Your timezone has been set to **{timezone}**. All timers and daily resets will now use your local time.",
            color=GREEN
        ),
        ephemeral=True
    )

# ---------------- SETUP PINS ----------------

PIN_GUIDES = {
    CLOCK_IN_CHANNEL_NAME: discord.Embed(
        title="🌱 HOW TO START A PRODUCTIVE SESSION",
        description=(
            "Before starting your productive session, set your goals for the day.\n\n"
            "**Step 1:** Use the `/work` command.\n\n"
            "**Step 2:** Enter your tasks separated by commas.\n\n"
            "Example:\n"
            "`/work Finish assignment, Attend meeting, Read 20 pages, Complete household chores`\n\n"
            "Once you start a productive session:\n"
            "✅ Your tasks are saved for the day\n"
            "✅ You can track your progress throughout the day\n"
            "✅ Your productive session officially begins\n\n"
            "**⚠️ Important**\n\n"
            "• You can only start one productive session per day.\n"
            "• As you work through your tasks, remember to keep a record of your focus time using any study tracker, focus timer, or productivity app of your choice.\n"
            "• To clock out later, upload a screenshot from the app you used (such as Forest, YPT, Pomodoro timers, or similar apps) showing your completed focus time.\n"
            "• Remember to clock out in {clock_out} before the time shown to you, otherwise your streak will break.\n"
            "• Studying or working alongside others in {plant_together} is optional but encouraged.\n\n"
            "🌿 Every productive session starts with a single step."
        ),
        color=GREEN
    ),
    PROGRESS_CHANNEL_NAME: discord.Embed(
        title="🔋 HOW TO TRACK YOUR PROGRESS",
        description=(
            "Use this channel to view and update your progress throughout the day.\n\n"
            "**To view your task list:**\n"
            "`/task_list`\n\n"
            "**To mark tasks as completed:**\n"
            "`/task_mark`\n\n"
            "Examples:\n"
            "`/task_mark 1`\n"
            "`/task_mark 1, 2, 3`\n\n"
            "**To unmark a completed task:**\n"
            "`/task_unmark`\n\n"
            "Example:\n"
            "`/task_unmark 2`\n\n"
            "Your progress updates automatically as you complete tasks and helps you track your daily goals.\n\n"
            "**Important:**\n"
            "• You must clock in before using this channel.\n"
            "• Completed tasks will be marked as finished in your task list.\n"
            "• Remember to clock out in {clock_out} when you're done studying.\n"
            "• Clock out within the time shown during clock-in, otherwise your streak will break.\n"
            "• Stay consistent, track your progress, and grow your streak day by day.\n\n"
            "🌿 Small progress is still progress."
        ),
        color=GREEN
    ),
    CLOCK_OUT_CHANNEL_NAME: discord.Embed(
        title="👑 HOW TO CLOCK OUT",
        description=(
            "When you've finished your productive session, clock out to record your progress and maintain your streak.\n\n"
            "**Step 1:** Complete your productive session.\n\n"
            "**Step 2:** Use the `/done` command and upload a screenshot from the app you used (such as Forest, YPT, Pomodoro timers, or similar apps) showing your completed focus time.\n\n"
            "Once you clock out:\n"
            "🔥 Your streak will be updated\n"
            "🦋 You will earn Lumigold\n"
            "📈 Your completed tasks will be recorded\n\n"
            "**⚠️ Important**\n\n"
            "• You must start a productive session before clocking out.\n"
            "• You can only clock out once per day.\n"
            "• A new day begins at 4:00 AM.\n"
            "• To maintain your streak, make sure you clock out before 3:59 AM.\n"
            "• If you miss the clock-out window, your streak may break.\n"
            "• The more tasks you complete, the more rewarding your progress becomes.\n\n"
            "**🌿 A Note on Honesty**\n\n"
            "This system is built on trust. Please upload genuine screenshots and report your progress honestly.\n\n"
            "Lumigold, streaks, and achievements are meant to celebrate your effort—not replace it. Being honest helps you build consistency, discipline, and habits that last far beyond this server.\n\n"
            "At the end of the day, you're not competing with anyone else. You're investing in yourself.\n\n"
            "🌱 Finish strong, celebrate your progress, and keep your streak growing."
        ),
        color=GREEN
    ),
    ROLE_CHANNEL_NAME: discord.Embed(
        title="🎭 Role Selection",
        description=(
            "Welcome, researcher!\n\n"
            "Before entering the lab, take a moment to choose a few roles that describe you.\n\n"
            "These roles help other researchers get to know you, find like-minded people, and make the community feel more connected.\n\n"
            "Choose as many roles as you'd like from the categories below.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "👤 **Pronouns**\n\n"
            "👩 She/Her\n"
            "👨 He/Him\n"
            "🧑 They/Them\n"
            "🌿 Ask Me\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "📚 **What Brings You Here?**\n\n"
            "📚 Student\n"
            "💼 Professional\n"
            "🌱 Habit Builder\n"
            "🎯 Accountability\n"
            "🧠 Self Improvement\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "🩺 **Field / Interest**\n\n"
            "🩺 Medicine\n"
            "⚖️ Law\n"
            "💻 Technology\n"
            "📊 Business\n"
            "🎨 Arts & Design\n"
            "🔬 Science\n"
            "📖 Humanities\n"
            "🌱 Other\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "📱 **Device**\n\n"
            "🍎 iOS\n"
            "🤖 Android\n"
            "💻 Desktop\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "🌍 **Region**\n\n"
            "🌏 Asia\n"
            "🌍 Europe\n"
            "🌎 Americas\n"
            "🌊 Oceania\n"
            "🌙 Middle East\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "⏰ **Productivity Style**\n\n"
            "☀️ Morning Person\n"
            "🌙 Night Owl\n"
            "🔄 Flexible\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "✨ **Almost There!**\n\n"
            "Your roles help personalize your Forest Lab experience and make it easier to connect with fellow researchers.\n\n"
            "Take a moment to choose the roles that best represent you.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "✅ **Next Up: Verification**\n\n"
            "Once you've selected your roles, proceed to the Verification section to unlock the full Forest Lab experience.\n\n"
            "🔓 After verification, all public areas of Forest Lab will become available to you."
        ),
        color=GREEN
    ),
    LAB_OVERVIEW_CHANNEL_NAME: discord.Embed(
        title="🌱 Welcome to Forest Lab",
        description=(
            "You have now agreed to both Discord's rules and Forest Lab's rules.\n\n"
            "Before entering the lab, here are some of the features waiting for you inside.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "🦋 **An Accountability System That Keeps You Consistent**\n\n"
            "Our productivity system is designed to help you stay accountable and build better habits.\n\n"
            "Start your day by creating a productive session, track your progress throughout the day, and clock out with a screenshot showing your completed focus time.\n\n"
            "As you stay consistent, you'll build streaks and earn Lumigold.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "🔥 **Build Your Streak**\n\n"
            "Every successful productive session contributes towards your streak.\n\n"
            "The longer you stay consistent, the higher your streak grows.\n\n"
            "Challenge yourself, stay disciplined, and watch your progress compound over time.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "🦋 **Earn Lumigold**\n\n"
            "Lumigold is the official currency of Forest Lab.\n\n"
            "You can earn Lumigold by completing productive sessions, maintaining streaks, participating in events, and contributing to the community.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "🛍️ **Forest Store**\n\n"
            "Use your Lumigold to unlock exclusive rewards such as:\n\n"
            "• Custom name colors 🎨\n"
            "• Exclusive server roles 🌟\n\n"
            "More rewards and collectibles may be added in future updates.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "☕ **Forest Café**\n\n"
            "Productivity is important, but so is rest.\n\n"
            "Relax, chat with fellow researchers, share your achievements, make friends, and unwind after a productive day.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "🌳 **Plant Together**\n\n"
            "Join productive sessions alongside other researchers, find accountability partners, and grow together as a community.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "🤖 **Commands**\n\n"
            "Most of Forest Lab's features are powered by {bot_mention}.\n\n"
            "Simply type `/` in any channel to view the commands available there.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "🔓 **Unlocking Forest Lab**\n\n"
            "The features mentioned above will become available once you complete the verification process.\n\n"
            "After verification, you'll gain access to:\n\n"
            "• 🌱 Begin Your Day\n"
            "• 🔋 Progress Board\n"
            "• 👑 Clock Out\n"
            "• ☕ Forest Café\n"
            "• 🌳 Plant Together\n"
            "• 🛍️ Forest Store\n"
            "• 🎉 Community Events\n"
            "• And much more!\n\n"
            "Complete the onboarding process to unlock the full Forest Lab experience.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "🌱 **Remember**\n\n"
            "Forest Lab isn't about perfection.\n\n"
            "It's about showing up, staying consistent, and becoming a little better every day.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "🦋 **Feeling excited to begin your journey?**\n\n"
            "React with your favorite emoji below and let us know you're ready to grow with us!\n\n"
            "🦋 🌱 🍄 🌿 ☘️ 🌻 🌳 🍃 🌷 🌸 🌼 🌙 ⭐ 🌈 🐸\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "🎭 **Next Up: Role Selection**\n\n"
            "Now let's personalize your Forest Lab experience!\n\n"
            "Head over to {role_channel} to choose roles that best describe you and help fellow researchers get to know you better."
        ),
        color=GREEN
    ),
}

@bot.tree.command(name="setup_pins")
@app_commands.default_permissions(administrator=True)
async def setup_pins(interaction: discord.Interaction):

    await interaction.response.defer(ephemeral=True)

    guild = interaction.guild

    replacements = {
        "{progress_board}": channel_mention(guild, PROGRESS_CHANNEL_NAME),
        "{clock_out}": channel_mention(guild, CLOCK_OUT_CHANNEL_NAME),
        "{plant_together}": channel_mention(guild, PLANT_TOGETHER_CHANNEL_NAME),
        "{role_channel}": channel_mention(guild, ROLE_CHANNEL_NAME),
        "{bot_mention}": bot.user.mention,
    }

    sent = []

    for channel_name_str, embed in PIN_GUIDES.items():
        channel = find_named_channel(guild, channel_name_str)
        if not channel:
            sent.append(f"❌ {channel_name_str} — channel not found")
            continue

        description = embed.description
        for placeholder, mention in replacements.items():
            description = description.replace(placeholder, mention)

        final_embed = discord.Embed(
            title=embed.title,
            description=description,
            color=embed.color
        )

        try:
            msg = await channel.send(embed=final_embed)

            if channel_name_str == LAB_OVERVIEW_CHANNEL_NAME:
                asyncio.create_task(add_all_reactions(msg, OVERVIEW_REACTION_EMOJIS))
            elif channel_name_str in (CLOCK_IN_CHANNEL_NAME, PROGRESS_CHANNEL_NAME, CLOCK_OUT_CHANNEL_NAME):
                await msg.pin()

            sent.append(f"✅ {channel.mention}")
        except Exception as e:
            sent.append(f"❌ {channel_name_str} — {e}")

    await interaction.followup.send(
        embed=discord.Embed(
            title="📌 Setup Complete",
            description="\n".join(sent),
            color=GREEN
        ),
        ephemeral=True
    )

# ---------------- LAB RULES ----------------

RULES_TEXT = """🌿 **Welcome to Forest Lab** 🌿

Welcome, researcher!

Forest Lab is a cozy productivity community where members come together to build better habits, stay accountable, and grow one productive session at a time.

Before entering the lab, please take a moment to read the rules below.

📌 **Discord Community Guidelines**
https://discord.com/guidelines

📌 **Discord Terms of Service**
https://discord.com/terms

━━━━━━━━━━━━━━━

> **#1.** This server follows Discord's Community Guidelines and Terms of Service.

> **#2.** Treat everyone with kindness and respect. Harassment, discrimination, bullying, and personal attacks are not allowed.

> **#3.** Please keep conversations friendly and appropriate. NSFW content is not permitted.

> **#4.** Use channels for their intended purpose and follow any channel-specific guidelines.

> **#5.** No spam, excessive self-promotion, advertisements, or unsolicited server invites.

> **#6.** Respect the privacy of others. Do not share personal information without permission.

> **#7.** Forest Lab is built on trust. Please be honest when reporting your progress and uploading screenshots.

> **#8.** Respect everyone's journey. We all grow at different speeds, so encourage others rather than compare or discourage them.

> **#9.** If you need help, feel free to reach out to a staff member.

> **#10.** Staff reserve the right to remove content or take moderation action when necessary to maintain a safe and welcoming environment.

> **#11.** If these rules are violated, {bot_mention} may temporarily remove your access to the lab or, in severe cases, permanently remove you from the community.

━━━━━━━━━━━━━━━

🌱 **Remember:** The goal isn't perfection—it's progress.

✅ By continuing, you acknowledge that you have read and agree to follow both Discord's rules and Forest Lab's rules.

━━━━━━━━━━━━━━━

🌿 **What's Next?**

📖 Learn about Forest Lab
🎭 Choose your roles
✅ Complete verification
🔓 Unlock the entire server

━━━━━━━━━━━━━━━

🦋 React with any emoji below to continue your journey through Forest Lab.

🔓 Upon successful verification, all public areas of Forest Lab—including productivity, community, study, and social spaces—will be unlocked for you.

━━━━━━━━━━━━━━━

**Next step:** Head over to {lab_overview} to continue your journey through Forest Lab."""

@bot.tree.command(name="setup_rules")
@app_commands.default_permissions(administrator=True)
async def setup_rules(interaction: discord.Interaction):

    global RULES_MESSAGE_ID

    await interaction.response.defer(ephemeral=True)

    channel = find_named_channel(interaction.guild, LAB_RULES_CHANNEL_NAME)
    if not channel:
        await interaction.followup.send(
            embed=invalid_embed(f"Channel {LAB_RULES_CHANNEL_NAME} not found."),
            ephemeral=True
        )
        return

    rules_text = RULES_TEXT.replace(
        "{lab_overview}",
        channel_mention(interaction.guild, LAB_OVERVIEW_CHANNEL_NAME)
    )

    embed = discord.Embed(
        description=rules_text,
        color=GREEN
    )

    msg = await channel.send(embed=embed)
    await msg.pin()

    RULES_MESSAGE_ID = msg.id

    asyncio.create_task(add_all_reactions(msg))

    await interaction.followup.send(
        embed=discord.Embed(
            description=f"✅ Rules posted and pinned in {channel.mention} with {len(RULES_REACTION_EMOJIS)} reaction emojis.",
            color=GREEN
        ),
        ephemeral=True
    )

async def add_all_reactions(msg, emojis=None):
    if emojis is None:
        emojis = RULES_REACTION_EMOJIS
    await asyncio.gather(*[msg.add_reaction(e) for e in emojis])

# ---------------- REACTION ROLES ----------------

ROLE_CATEGORIES = [
    {
        "icon": "👤",
        "name": "Pronouns",
        "options": [
            ("💃", "she/her"),
            ("🕺", "he/him"),
            ("🤷", "prefer not to say"),
        ],
    },
    {
        "icon": "",
        "name": "Device",
        "options": [
            ("🍎", "iOS"),
            ("🤖", "Android"),
            ("💻", "Desktop"),
        ],
    },
    {
        "icon": "📚",
        "name": "What Brings You Here?",
        "options": [
            ("📚", "Student"),
            ("💼", "Professional"),
            ("🌱", "Habit Builder"),
            ("🎯", "Accountability"),
            ("🧠", "Self Improvement"),
        ],
    },
    {
        "icon": "🩺",
        "name": "Field / Interest",
        "options": [
            ("🩺", "Medicine"),
            ("⚖️", "Law"),
            ("💻", "Technology"),
            ("📊", "Business"),
            ("🎨", "Arts & Design"),
            ("🔬", "Science"),
            ("📖", "Humanities"),
            ("🌱", "Other"),
        ],
    },
    {
        "icon": "🌍",
        "name": "Region",
        "options": [
            ("🌏", "Asia"),
            ("🌍", "Europe"),
            ("🌎", "Americas"),
            ("🌊", "Oceania"),
            ("🌙", "Middle East"),
        ],
    },
    {
        "icon": "⏰",
        "name": "Productivity Style",
        "options": [
            ("☀️", "Morning Person"),
            ("🌙", "Night Owl"),
            ("🔄", "Flexible"),
        ],
    },
]

@bot.tree.command(name="setup_roles")
@app_commands.default_permissions(administrator=True)
async def setup_roles(interaction: discord.Interaction):

    await interaction.response.defer(ephemeral=True)

    channel = find_named_channel(interaction.guild, ROLE_CHANNEL_NAME)
    if not channel:
        await interaction.followup.send(
            embed=invalid_embed(f"Channel {ROLE_CHANNEL_NAME} not found."),
            ephemeral=True
        )
        return

    cursor.execute("DELETE FROM role_reactions")
    conn.commit()

    all_emojis = []

    for category in ROLE_CATEGORIES:
        for emoji, role_name in category["options"]:
            role = discord.utils.get(interaction.guild.roles, name=role_name)
            if role:
                all_emojis.append((emoji, role.id))
            else:
                role = await interaction.guild.create_role(
                    name=role_name,
                    reason="Created by Dr. Sprout for reaction roles"
                )
                all_emojis.append((emoji, role.id))

    added_count = 0

    for i, category in enumerate(ROLE_CATEGORIES):
        if i > 0:
            await channel.send("‎")

        if i == 0:
            lines = [
                "🎭 **Role Selection**",
                "",
                "Welcome, researcher!",
                "",
                "Before entering the lab, take a moment to choose a few roles that describe you.",
                "",
                "These roles help other researchers get to know you, find like-minded people, and make the community feel more connected.",
                "",
                "Choose as many roles as you'd like from the categories below.",
                "",
                f"{category['icon']} **{category['name']}**",
                "",
                "━━━━━━━━━━━━━━━",
            ]
        else:
            heading = f"**{category['name']}**"
            if category["icon"]:
                heading = f"{category['icon']} {heading}"
            lines = [
                heading,
                "",
                "━━━━━━━━━━━━━━━",
            ]

        for cat_emoji, role_name in category["options"]:
            lines.append(f"{cat_emoji} {role_name}")

        msg = await channel.send("\n".join(lines))

        reaction_emojis = []
        for emoji, role_id in all_emojis:
            category_emojis = [e for e, _ in category["options"]]
            if emoji in category_emojis:
                clean_emoji = normalize_emoji(emoji)
                cursor.execute(
                    "INSERT OR REPLACE INTO role_reactions (message_id, emoji, role_id) VALUES (?, ?, ?)",
                    (msg.id, clean_emoji, role_id)
                )
                reaction_emojis.append(emoji)

        conn.commit()
        asyncio.create_task(add_all_reactions(msg, reaction_emojis))
        added_count += len(reaction_emojis)

    await channel.send("‎")

    final_lines = [
        "━━━━━━━━━━━━━━━",
        "",
        "✨ **Almost There!**",
        "",
        "Your roles help personalize your Forest Lab experience and make it easier to connect with fellow researchers.",
        "",
        "Take a moment to choose the roles that best represent you.",
        "",
        "━━━━━━━━━━━━━━━",
        "",
        "✅ **Next Up: Verification**",
        "",
        f"Once you've selected your roles, head over to {channel_mention(interaction.guild, VERIFICATION_CHANNEL_NAME)} to complete verification and unlock the full Forest Lab experience.",
        "",
        "🔓 After verification, all public areas of Forest Lab will become available to you.",
    ]
    await channel.send("\n".join(final_lines))

    result = f"✅ Role selection posted in {channel.mention} with {added_count} reaction emojis."

    await interaction.followup.send(
        embed=discord.Embed(
            description=result,
            color=GREEN
        ),
        ephemeral=True
    )

def normalize_emoji(emoji):
    return emoji.replace("\ufe0f", "")

@bot.event
async def on_raw_reaction_add(payload):

    if payload.user_id == bot.user.id:
        return

    reaction_emoji = normalize_emoji(str(payload.emoji))

    cursor.execute(
        "SELECT role_id FROM role_reactions WHERE message_id=? AND emoji=?",
        (payload.message_id, reaction_emoji)
    )
    row = cursor.fetchone()
    if not row:
        return

    guild = bot.get_guild(payload.guild_id)
    if not guild:
        return

    role = guild.get_role(row[0])
    if not role:
        return

    member = payload.member or guild.get_member(payload.user_id)
    if not member or member.bot:
        return

    try:
        await member.add_roles(role, reason="Reaction role")
    except discord.Forbidden:
        pass

@bot.event
async def on_raw_reaction_remove(payload):

    if payload.user_id == bot.user.id:
        return

    reaction_emoji = normalize_emoji(str(payload.emoji))

    cursor.execute(
        "SELECT role_id FROM role_reactions WHERE message_id=? AND emoji=?",
        (payload.message_id, reaction_emoji)
    )
    row = cursor.fetchone()
    if not row:
        return

    guild = bot.get_guild(payload.guild_id)
    if not guild:
        return

    role = guild.get_role(row[0])
    if not role:
        return

    member = guild.get_member(payload.user_id) if guild else None
    if not member or member.bot:
        return

    try:
        await member.remove_roles(role, reason="Reaction role removed")
    except discord.Forbidden:
        pass

@bot.event
async def on_message(message):

    if message.author.bot:
        return

    if message.guild:
        if channel_name(message.channel) not in OPEN_CHAT_CHANNELS:
            if not message.author.guild_permissions.administrator:
                staff_role = discord.utils.get(message.guild.roles, name=STAFF_ROLE_NAME)
                if not staff_role or staff_role not in message.author.roles:
                    try:
                        await message.delete()
                    except discord.Forbidden:
                        pass
                    try:
                        await message.author.send(
                            embed=invalid_embed("You cannot send messages here. Only admins and staff can use this channel.")
                        )
                    except discord.Forbidden:
                        pass
                    return

    if channel_name(message.channel) == PROGRESS_CHANNEL_NAME and has_forbidden_hashtag(message.content):

        await message.channel.send(
            content=message.author.mention,
            embed=hashtag_invalid_embed(),
            allowed_mentions=USER_ONLY_MENTIONS,
            silent=True
        )
        return

    if channel_name(message.channel) == CLOCK_OUT_CHANNEL_NAME:

        if has_forbidden_hashtag(message.content):

            await message.channel.send(
                content=message.author.mention,
                embed=hashtag_invalid_embed(),
                allowed_mentions=USER_ONLY_MENTIONS,
                silent=True
            )
            return

        await message.channel.send(
            content=message.author.mention,
            embed=invalid_embed(
                "Use `/done` and attach your screenshot there. That keeps the clock-out result silent for the server."
            ),
            allowed_mentions=USER_ONLY_MENTIONS,
            silent=True
        )

        return

    await bot.process_commands(message)

# ---------------- VERIFICATION ----------------

VERIFIED_ROLE_NAME = "Verified"
PUBLIC_CHANNELS = {
    WELCOME_CHANNEL_NAME,
    LAB_RULES_CHANNEL_NAME,
    LAB_OVERVIEW_CHANNEL_NAME,
    ROLE_CHANNEL_NAME,
    VERIFICATION_CHANNEL_NAME,
}
verification_goals = {}
persistent_views_store = []

GOAL_OPTIONS = [
    ("📚", "Study Consistently"),
    ("🎯", "Stay Accountable"),
    ("🌱", "Build Better Habits"),
    ("⚡", "Improve Focus"),
    ("📈", "Become More Productive"),
    ("🧠", "Self Improvement"),
]

class VerifyButton(discord.ui.Button):
    def __init__(self):
        super().__init__(
            label="✅ Verify",
            style=discord.ButtonStyle.success,
            custom_id="verify_confirm"
        )

    async def callback(self, interaction):
        try:
            user_id = interaction.user.id
            goal = verification_goals.get(user_id)
            if not goal:
                await interaction.response.send_message("Select a goal first by clicking one of the options above!", ephemeral=True)
                return

            guild = interaction.guild
            role = discord.utils.get(guild.roles, name=VERIFIED_ROLE_NAME)
            if not role:
                role = await guild.create_role(name=VERIFIED_ROLE_NAME, reason="Verification role")

            if role in interaction.user.roles:
                await interaction.response.send_message("You're already verified!", ephemeral=True)
                return

            await interaction.user.add_roles(role, reason="Completed verification")

            await interaction.response.send_message(
                f"✅ You've been verified! Your goal: **{goal}**. Forest Lab is now unlocked.\n\n"
                f"📖 **Next step:** Head over to {channel_mention(interaction.guild, GETTING_STARTED_CHANNEL_NAME)} for a guide on getting started.\n\n"
                f"🕐 **Set your timezone** — pick yours below so your streak resets at your own midnight:",
                view=TimezoneView(),
                ephemeral=True
            )
        except Exception as e:
            print(f"VerifyButton error: {e}")


class GoalButton(discord.ui.Button):
    def __init__(self, emoji, label):
        super().__init__(
            label=label,
            emoji=emoji,
            style=discord.ButtonStyle.secondary,
            custom_id=f"goal_{label.lower().replace(' ', '_')}"
        )

    async def callback(self, interaction):
        try:
            verification_goals[interaction.user.id] = self.label
            await interaction.response.send_message(f"✅ Selected: **{self.label}**. Now click **Verify** below.", ephemeral=True)
        except Exception as e:
            print(f"GoalButton error: {e}")


class RegionSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label=region, value=region, emoji=data["emoji"])
            for region, data in REGION_TIMEZONES.items()
        ]
        super().__init__(placeholder="Select your region...", options=options, custom_id="region_select")

    async def callback(self, interaction):
        region = self.values[0]
        try:
            tz_view = discord.ui.View(timeout=300)
            tz_view.add_item(TimezoneByRegionSelect(region, REGION_TIMEZONES[region]["zones"]))
            await interaction.response.edit_message(
                content=f"🌍 **{region}** — pick your timezone:",
                view=tz_view
            )
        except Exception as e:
            print(f"RegionSelect error: {e}")


class TimezoneByRegionSelect(discord.ui.Select):
    def __init__(self, region, timezones):
        options = [discord.SelectOption(label=tz, value=tz) for tz in timezones]
        super().__init__(placeholder="Choose your timezone...", options=options, custom_id=f"tz_region_{region}")
        self.region = region

    async def callback(self, interaction):
        tz_value = self.values[0]
        await interaction.response.defer(ephemeral=True)
        try:
            cursor.execute("UPDATE users SET timezone=? WHERE user_id=?", (tz_value, interaction.user.id))
            conn.commit()
            await interaction.followup.send(
                f"✅ Timezone set to **{tz_value}**. Your daily streak will reset at 4 AM your local time.\n\n"
                f"🌱 **Next step:** stop by {channel_mention(interaction.guild, INTRO_CHANNEL_NAME)} and introduce yourself to the community!\n\n"
                f"Tell us a little about yourself, what brought you to Forest Lab, and what goals you're working towards. We'd love to get to know you. 🐱",
                ephemeral=True
            )
        except Exception as e:
            print(f"TimezoneByRegionSelect error: {e}")


class RegionView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=300)
        self.add_item(RegionSelect())


class TimezoneSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label=tz, value=tz)
            for tz in COMMON_TIMEZONES
        ]
        options.append(discord.SelectOption(
            label="Other...",
            value="__other__",
            description="Browse all timezones by region",
            emoji="🌍"
        ))
        super().__init__(
            placeholder="Choose your timezone...",
            options=options,
            custom_id="tz_select"
        )

    async def callback(self, interaction):
        if self.values[0] == "__other__":
            await interaction.response.defer(ephemeral=False)
            try:
                region_view = RegionView()
                await interaction.followup.send(
                    "🌍 **Select your region:**",
                    view=region_view,
                    ephemeral=True
                )
            except Exception as e:
                print(f"Other timezone error: {e}")
            return

        tz_value = self.values[0]
        await interaction.response.defer(ephemeral=True)
        try:
            cursor.execute("UPDATE users SET timezone=? WHERE user_id=?", (tz_value, interaction.user.id))
            conn.commit()
            await interaction.followup.send(
                f"✅ Timezone set to **{tz_value}**. Your daily streak will reset at 4 AM your local time.\n\n"
                f"🌱 **Next step:** stop by {channel_mention(interaction.guild, INTRO_CHANNEL_NAME)} and introduce yourself to the community!\n\n"
                f"Tell us a little about yourself, what brought you to Forest Lab, and what goals you're working towards. We'd love to get to know you. 🐱",
                ephemeral=True
            )
        except Exception as e:
            print(f"TimezoneSelect error: {e}")


class TimezoneView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=300)
        self.add_item(TimezoneSelect())


@bot.tree.command(name="setup_verification")
@app_commands.default_permissions(administrator=True)
async def setup_verification(interaction: discord.Interaction):

    await interaction.response.defer(ephemeral=True)

    channel = find_named_channel(interaction.guild, VERIFICATION_CHANNEL_NAME)
    if not channel:
        await interaction.followup.send(
            embed=invalid_embed(f"Channel {VERIFICATION_CHANNEL_NAME} not found."),
            ephemeral=True
        )
        return

    lines = [
        "✅ **Verification**",
        "",
        "Congratulations, researcher!",
        "",
        "You've reached the final step before entering Forest Lab.",
        "",
        "Before unlocking the lab, tell us what brought you here.",
        "",
        "🌱 **What is your main goal?**",
        "",
        "Select the option that best describes you.",
        "",
        "━━━━━━━━━━━━━━━",
    ]

    cursor.execute("DELETE FROM persistent_views WHERE view_type LIKE 'verification_%'")
    conn.commit()

    goal_view = discord.ui.View(timeout=None)

    for emoji, label in GOAL_OPTIONS:
        button = GoalButton(emoji, label)
        goal_view.add_item(button)

    msg1 = await channel.send("\n".join(lines), view=goal_view)

    cursor.execute("INSERT OR REPLACE INTO persistent_views VALUES (?, ?)",
                   (msg1.id, "verification_goals"))
    conn.commit()

    await channel.send("‎")

    closing_lines = [
        "━━━━━━━━━━━━━━━",
        "",
        "Once you've selected your goal, click **Verify** below to unlock Forest Lab.",
        "",
        "🔓 After verification, all public areas of Forest Lab will become available to you.",
    ]

    verify_view = discord.ui.View(timeout=None)
    verify_view.add_item(VerifyButton())

    msg2 = await channel.send("\n".join(closing_lines), view=verify_view)

    cursor.execute("INSERT OR REPLACE INTO persistent_views VALUES (?, ?)",
                   (msg2.id, "verification_verify"))
    conn.commit()

    await interaction.followup.send(
        embed=discord.Embed(
            description=f"✅ Verification posted in {channel.mention}.",
            color=GREEN
        ),
        ephemeral=True
    )


@bot.tree.command(name="setup_getting_started")
@app_commands.default_permissions(administrator=True)
async def setup_getting_started(interaction: discord.Interaction):

    await interaction.response.defer(ephemeral=True)

    channel = find_named_channel(interaction.guild, GETTING_STARTED_CHANNEL_NAME)
    if not channel:
        await interaction.followup.send(
            embed=invalid_embed(f"Channel {GETTING_STARTED_CHANNEL_NAME} not found."),
            ephemeral=True
        )
        return

    embed = discord.Embed(
        title="🌱 New User Guide",
        description=(
            "Welcome to the Forest Lab! Here's everything you need to get started.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "**📚 Productivity**\n\n"
            "Track your daily focus sessions with our clock-in/out system:\n\n"
            f"🕒 {channel_mention(interaction.guild, CLOCK_IN_CHANNEL_NAME)}\n"
            "→ Start your session with `/work` and list your tasks.\n\n"
            f"📊 {channel_mention(interaction.guild, PROGRESS_CHANNEL_NAME)}\n"
            "→ Track your progress, mark tasks done with `/task_mark`.\n\n"
            f"📸 {channel_mention(interaction.guild, CLOCK_OUT_CHANNEL_NAME)}\n"
            "→ End your session with `/done` and upload your focus screenshot.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "**👥 Study Together**\n\n"
            "Study with others in real-time:\n\n"
            f"🦚 {channel_mention(interaction.guild, HOST_ROOM_CHANNEL_NAME)}\n"
            "→ Use `/host` to create a study session (app, duration, link).\n\n"
            f"🌳 {channel_mention(interaction.guild, PLANT_TOGETHER_CHANNEL_NAME)}\n"
            "→ Join live study sessions posted by other members.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "**☕ Chill & Socialize**\n\n"
            f"{channel_mention(interaction.guild, COFFEE_HANGOUT_CHANNEL_NAME)}\n"
            "→ Chat freely with the community, take breaks, and hang out.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "**🛍️ Shop & Rewards**\n\n"
            "Spend your hard-earned Lumigold:\n\n"
            f"🛠️ {channel_mention(interaction.guild, MART_INSTRUCTIONS_CHANNEL_NAME)}\n"
            "→ Learn how the shop works.\n\n"
            f"🛒 {channel_mention(interaction.guild, SHOP_INVENTORY_CHANNEL_NAME)}\n"
            "→ Browse available items and color roles.\n\n"
            f"🛍️ {channel_mention(interaction.guild, SHOP_CHANNEL_NAME)}\n"
            "→ Buy items with `/buycolor`, `/buypass`, and equip with `/equip`.\n\n"
            f"🎒 {channel_mention(interaction.guild, BAG_CHANNEL_NAME)}\n"
            "→ View your purchased items with `/bag`.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "💡 **Tip:** Check the pinned messages in each channel for detailed guides.\n\n"
            f"Now head over to {channel_mention(interaction.guild, INTRO_CHANNEL_NAME)} and introduce yourself! 🗣️\n\n"
            "Happy growing! 🌱"
        ),
        color=GREEN
    )

    msg = await channel.send(embed=embed)
    await msg.pin()

    await interaction.followup.send(
        embed=discord.Embed(
            description=f"✅ Getting Started guide posted and pinned in {channel.mention}.",
            color=GREEN
        ),
        ephemeral=True
    )


# ---------------- MART INSTRUCTIONS ----------------

@bot.tree.command(name="setup_mart_instructions")
@app_commands.default_permissions(administrator=True)
async def setup_mart_instructions(interaction: discord.Interaction):

    await interaction.response.defer(ephemeral=True)

    channel = find_named_channel(interaction.guild, MART_INSTRUCTIONS_CHANNEL_NAME)
    if not channel:
        await interaction.followup.send(
            embed=invalid_embed(f"Channel {MART_INSTRUCTIONS_CHANNEL_NAME} not found."),
            ephemeral=True
        )
        return

    lines = [
        f"🛍️ Welcome to the Forest Mart!",
        "",
        f"So... you've been collecting {LUMIGOLD}",
        "",
        "Now you're probably wondering what you can do with it.",
        "",
        f"Well, this is the place where all your hard-earned {LUMIGOLD} can be spent. 🌱",
        "━━━━━━━━━━━━━━━",
        f"💰 How much {LUMIGOLD} do I have?",
        "",
        f"Use `/balance` in {channel_mention(interaction.guild, SHOP_CHANNEL_NAME)} and {interaction.client.user.mention} will tell you how much {LUMIGOLD} you're carrying.",
        "━━━━━━━━━━━━━━━",
        "📦 Want to see what's available?",
        "",
        f"Head over to {channel_mention(interaction.guild, SHOP_INVENTORY_CHANNEL_NAME)} to browse all currently available rewards.",
        "",
        f"That's where you'll find everything you can unlock with your {LUMIGOLD}.",
        "━━━━━━━━━━━━━━━",
        "🛒 Ready to buy something?",
        "",
        "Found something you like?",
        "",
        f"Head over to {channel_mention(interaction.guild, SHOP_CHANNEL_NAME)} and use `/buycolor` or `/buypass` to purchase an item.",
        "",
        f"Just make sure you've saved enough {LUMIGOLD} first. 👀",
        "━━━━━━━━━━━━━━━",
        "🎒 Where do my purchases go?",
        "",
        f"Every item you purchase will be stored in your {channel_mention(interaction.guild, BAG_CHANNEL_NAME)}.",
        "",
        "Think of it as your personal collection of rewards and unlocks.",
        "━━━━━━━━━━━━━━━",
        "🪪 Rest Day Pass",
        "",
        "Need a day off tomorrow?",
        "",
        "A Rest Day Pass allows you to take the next day off without breaking your streak.",
        "",
        f"🐌 Important:",
        "",
        "• Rest Day Passes must be activated before the day you plan to take off.",
        "• A pass only covers one day.",
        "• Using a Rest Day Pass does not increase your streak — it simply preserves it.",
        "• Rest Day Passes are meant for busy days, travel, events, or unexpected situations.",
        "",
        "Plan ahead and use them wisely. 🌱",
        "━━━━━━━━━━━━━━━",
        f"🌱 A little advice from {interaction.client.user.mention}...",
        "",
        f"Don't worry about spending your {LUMIGOLD} right away.",
        "",
        f"Sometimes the best rewards are worth saving up for. {LUMIGOLD}",
        "",
        "Happy shopping! 🛍️",
    ]

    msg = await channel.send("\n".join(lines))

    await interaction.followup.send(
        embed=discord.Embed(
            description=f"✅ Mart instructions posted in {channel.mention}.",
            color=GREEN
        ),
        ephemeral=True
    )


# ---------------- SHOP INVENTORY ----------------

COLOR_ROLES = [
    ("Water Spirit Blue",     discord.Color.from_rgb(100, 180, 255), 120),
    ("Plum Blossom Pink",     discord.Color.from_rgb(255, 150, 200), 120),
    ("Lily White",            discord.Color.from_rgb(230, 230, 235), 120),
    ("Pumpkin Orange",        discord.Color.from_rgb(255, 165,  80), 120),
    ("Rose Red",              discord.Color.from_rgb(220,  50,  50), 140),
    ("Wisteria Purple",       discord.Color.from_rgb(180, 130, 220), 140),
    ("Banana Yellow",         discord.Color.from_rgb(255, 230, 100), 140),
]

@bot.tree.command(name="setup_shop_inventory")
@app_commands.default_permissions(administrator=True)
async def setup_shop_inventory(interaction: discord.Interaction):

    await interaction.response.defer(ephemeral=True)

    channel = find_named_channel(interaction.guild, SHOP_INVENTORY_CHANNEL_NAME)
    if not channel:
        await interaction.followup.send(
            embed=invalid_embed(f"Channel {SHOP_INVENTORY_CHANNEL_NAME} not found."),
            ephemeral=True
        )
        return

    role_mentions = []
    for name, color, price in COLOR_ROLES:
        role = discord.utils.get(interaction.guild.roles, name=name)
        if not role:
            role = await interaction.guild.create_role(name=name, color=color, reason="Shop inventory color role")
        role_mentions.append((role.mention, price))

    lines = []
    for i, (mention, price) in enumerate(role_mentions):
        lines.append(f"{mention} — {price}{LUMIGOLD}")

    description = (
        "Want to add some color to your name? 🎨\n\n"
        "Here are the currently available color roles:\n\n"
        "━━━━━━━━━━━━━━━\n\n"
        + "\n".join(lines[:4])
        + "\n\n━━━━━━━━━━━━━━━\n\n"
        + "\n".join(lines[4:])
        + "\n\n━━━━━━━━━━━━━━━\n\n"
        f"🪪 **Rest Day Pass** — 120 {LUMIGOLD}\n\n"
        "Need a break tomorrow?\n\n"
        "A Rest Day Pass allows you to take the next day off without breaking your streak.\n\n"
        f"🐌 **Important:**\n\n"
        "• Must be activated before the day you plan to take off.\n"
        "• Covers one day only.\n"
        "• Does not increase your streak.\n"
        "• Simply preserves your current streak.\n\n"
        "━━━━━━━━━━━━━━━\n\n"
        f"Use `/buycolor (color name)` in {channel_mention(interaction.guild, SHOP_CHANNEL_NAME)} to purchase an item.\n"
        f"Use `/equip (color name)` in {channel_mention(interaction.guild, SHOP_CHANNEL_NAME)} to equip it.\n"
        f"Use `/rest` in {channel_mention(interaction.guild, SHOP_CHANNEL_NAME)} to activate a Rest Day Pass (clock in & out first)."
    )

    embed = discord.Embed(
        title="📦 Forest Mart Inventory",
        description=description,
        color=GREEN
    )

    await channel.send(embed=embed)

    await interaction.followup.send(
        embed=discord.Embed(
            description=f"✅ Shop inventory posted in {channel.mention}.",
            color=GREEN
        ),
        ephemeral=True
    )


@bot.tree.command(name="setup_host_room")
@app_commands.default_permissions(administrator=True)
async def setup_host_room(interaction: discord.Interaction):

    await interaction.response.defer(ephemeral=True)

    channel = find_named_channel(interaction.guild, HOST_ROOM_CHANNEL_NAME)
    if not channel:
        await interaction.followup.send(
            embed=invalid_embed(f"Channel {HOST_ROOM_CHANNEL_NAME} not found."),
            ephemeral=True
        )
        return

    embed = discord.Embed(
        title="🎙️ Host Room",
        description=(
            "Welcome to Host Room! 🌱\n\n"
            "This is where you can create study sessions for other members to join.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "**How It Works**\n\n"
            "🌸 Use the `/host` command.\n\n"
            "🌸 Fill in the required details:\n\n"
            "📱 App\n"
            "⏰ Duration\n"
            "🕒 Starting In\n"
            "🔗 Session Link\n\n"
            "🌸 Submit the form.\n\n"
            "The bot will automatically create a study session post in 🌿 Plant Together for everyone to see and join.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "**Supported Apps**\n\n"
            "You may use any study or productivity app that allows others to join your session.\n\n"
            "Examples include:\n\n"
            "🌸 YPT (Yeolpumta)\n"
            "🌸 FLIP\n"
            "🌸 Forest\n"
            "🌸 Study Bunny\n"
            "🌸 Focus To-Do\n"
            "🌸 Virtual study rooms\n"
            "🌸 Any other study platform\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "**Example**\n\n"
            "If you enter: 📱 App: YPT ⏰ Duration: 2 Hours 🕒 Starting In: 15 Minutes 🔗 Session Link\n\n"
            "The bot will automatically create a study session post in 🌿 Plant Together with the join link and start time.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "**Hosting Guidelines**\n\n"
            "🌸 Double-check that your session link is valid before submitting.\n"
            "🌸 Only host study, productivity, or accountability sessions.\n"
            "🌸 Set an accurate start time so members can join on time.\n"
            "🌸 Keep session names and links appropriate for all members.\n"
            "🌸 Avoid spamming or creating duplicate sessions.\n\n"
            "Happy hosting, and may your study garden continue to grow! 🐼"
        ),
        color=GREEN
    )

    msg = await channel.send(embed=embed)
    await msg.pin()

    await interaction.followup.send(
        embed=discord.Embed(
            description=f"✅ Host room guide posted and pinned in {channel.mention}.",
            color=GREEN
        ),
        ephemeral=True
    )


@bot.tree.command(name="setup_idea_box")
@app_commands.default_permissions(administrator=True)
async def setup_idea_box(interaction: discord.Interaction):

    await interaction.response.defer(ephemeral=True)

    channel = find_named_channel(interaction.guild, IDEA_BOX_CHANNEL_NAME)
    if not channel:
        await interaction.followup.send(
            embed=invalid_embed(f"Channel {IDEA_BOX_CHANNEL_NAME} not found."),
            ephemeral=True
        )
        return

    embed = discord.Embed(
        title="💡 Idea Box",
        description=(
            "Have an idea that could make the server better? We'd love to hear it!\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "**What You Can Suggest**\n\n"
            "✨ New features\n"
            "✨ Events & challenges\n"
            "✨ Shop items & rewards\n"
            "✨ New channels\n"
            "✨ Study/productivity systems\n"
            "✨ Bot improvements\n"
            "✨ Community activities\n\n"
            "━━━━━━━━━━━━━━━\n\n"
            "**Before Submitting**\n\n"
            "📝 Be clear and specific about your idea.\n"
            "🤝 Keep suggestions constructive and respectful."
        ),
        color=GREEN
    )

    msg = await channel.send(embed=embed)
    await msg.pin()

    await interaction.followup.send(
        embed=discord.Embed(
            description=f"✅ Idea box guide posted and pinned in {channel.mention}.",
            color=GREEN
        ),
        ephemeral=True
    )


@bot.tree.command(name="setup_verification_gate")
@app_commands.default_permissions(administrator=True)
async def setup_verification_gate(interaction: discord.Interaction):

    await interaction.response.defer(ephemeral=True)

    guild = interaction.guild
    verified_role = discord.utils.get(guild.roles, name=VERIFIED_ROLE_NAME)
    if not verified_role:
        verified_role = await guild.create_role(name=VERIFIED_ROLE_NAME, reason="Verification gate setup")

    all_channel_names = {
        WELCOME_CHANNEL_NAME,
        LAB_RULES_CHANNEL_NAME,
        LAB_OVERVIEW_CHANNEL_NAME,
        CLOCK_IN_CHANNEL_NAME,
        PROGRESS_CHANNEL_NAME,
        CLOCK_OUT_CHANNEL_NAME,
        PLANT_TOGETHER_CHANNEL_NAME,
        COFFEE_HANGOUT_CHANNEL_NAME,
        ROLE_CHANNEL_NAME,
        VERIFICATION_CHANNEL_NAME,
        GETTING_STARTED_CHANNEL_NAME,
        HOST_ROOM_CHANNEL_NAME,
        MART_INSTRUCTIONS_CHANNEL_NAME,
        SHOP_INVENTORY_CHANNEL_NAME,
        SHOP_CHANNEL_NAME,
        BAG_CHANNEL_NAME,
        IDEA_BOX_CHANNEL_NAME,
        INTRO_CHANNEL_NAME,
    }

    results = []
    bot_member = guild.me
    bot_top_role = bot_member.top_role
    for channel_name_str in all_channel_names:
        channel = find_named_channel(guild, channel_name_str)
        if not channel:
            results.append(f"❌ {channel_name_str} — not found")
            continue

        try:
            if channel_name_str in PUBLIC_CHANNELS:
                await channel.set_permissions(guild.default_role, read_messages=True, send_messages=None)
                await channel.set_permissions(verified_role, overwrite=None)
                results.append(f"🔓 {channel.mention} — public")
            else:
                if bot_top_role != guild.default_role:
                    await channel.set_permissions(bot_top_role, read_messages=True, send_messages=True)
                await channel.set_permissions(verified_role, read_messages=True, send_messages=True)
                await channel.set_permissions(guild.default_role, read_messages=False, send_messages=False)
                results.append(f"🔒 {channel.mention} — verified only")
        except discord.Forbidden as e:
            results.append(f"⚠️ {channel.mention} — {e}")

    await interaction.followup.send(
        embed=discord.Embed(
            title="🔐 Verification Gate Setup",
            description="\n".join(results),
            color=GREEN
        ),
        ephemeral=True
    )


# ---------------- SHOP COMMANDS ----------------

def get_color_role_price(name):
    for n, c, p in COLOR_ROLES:
        if n.lower() == name.lower():
            return p
    return None

def get_color_role_color(name):
    for n, c, p in COLOR_ROLES:
        if n.lower() == name.lower():
            return c
    return None


@bot.tree.command(name="balance")
async def balance(interaction: discord.Interaction):

    if channel_name(interaction.channel) != SHOP_CHANNEL_NAME:
        await interaction.response.send_message(
            embed=invalid_embed(f"This command only works in {channel_mention(interaction.guild, SHOP_CHANNEL_NAME)}"),
            ephemeral=True
        )
        return

    await interaction.response.defer(ephemeral=True)
    create_user(interaction.user.id)
    user = get_user(interaction.user.id)
    gold = user[3]

    await interaction.followup.send(
        embed=discord.Embed(
            description=f"💰 You have **{gold}** {LUMIGOLD}",
            color=GREEN
        ),
        ephemeral=True
    )


@bot.tree.command(name="buycolor")
@app_commands.describe(color_name="The color role to purchase")
async def buycolor(interaction: discord.Interaction, color_name: str):

    if channel_name(interaction.channel) != SHOP_CHANNEL_NAME:
        await interaction.response.send_message(
            embed=invalid_embed(f"This command only works in {channel_mention(interaction.guild, SHOP_CHANNEL_NAME)}"),
            ephemeral=True
        )
        return

    match = None
    for n, c, p in COLOR_ROLES:
        if n.lower() == color_name.lower():
            match = n
            break
    if not match:
        await interaction.response.send_message(
            embed=invalid_embed(f"Unknown color: **{color_name}**. Choose from Water Spirit Blue, Plum Blossom Pink, Lily White, Pumpkin Orange, Rose Red, Wisteria Purple, or Banana Yellow."),
            ephemeral=True
        )
        return

    await interaction.response.defer(ephemeral=False)
    create_user(interaction.user.id)

    cursor.execute("SELECT role_name FROM purchased_roles WHERE user_id=? AND role_name=?", (interaction.user.id, match))
    if cursor.fetchone():
        await interaction.followup.send(
            embed=invalid_embed(f"You already own **{match}**. Use `/equip {match}` to equip it."),
            ephemeral=True
        )
        return

    price = get_color_role_price(match)
    user = get_user(interaction.user.id)
    gold = user[3]
    if gold < price:
        await interaction.followup.send(
            embed=invalid_embed(f"You need **{price}{LUMIGOLD}** to buy **{match}**, but you only have **{gold}{LUMIGOLD}**."),
            ephemeral=True
        )
        return

    cursor.execute("UPDATE users SET lumigold=lumigold-? WHERE user_id=?", (price, interaction.user.id))
    cursor.execute("INSERT INTO purchased_roles VALUES (?, ?)", (interaction.user.id, match))
    conn.commit()

    guild_role = discord.utils.get(interaction.guild.roles, name=match)
    if not guild_role:
        role_color = get_color_role_color(match) or discord.Color.default()
        guild_role = await interaction.guild.create_role(name=match, color=role_color, reason="Buycolor auto-create")
    await interaction.user.add_roles(guild_role)

    tz = user_tz(interaction.user.id)
    now = datetime.now(tz).strftime("%d %b %Y, %I:%M %p")

    await interaction.followup.send(
        embed=discord.Embed(
            description=f"{interaction.user.mention}\nYou have successfully purchased **{match}** on {now}.",
            color=get_color_role_color(match) or GREEN
        )
    )


@bot.tree.command(name="equip")
@app_commands.describe(color="The color role to equip")
async def equip(interaction: discord.Interaction, color: str):

    if channel_name(interaction.channel) != SHOP_CHANNEL_NAME:
        await interaction.response.send_message(
            embed=invalid_embed(f"This command only works in {channel_mention(interaction.guild, SHOP_CHANNEL_NAME)}"),
            ephemeral=True
        )
        return

    match = None
    for n, c, p in COLOR_ROLES:
        if n.lower() == color.lower():
            match = n
            break
    if not match:
        await interaction.response.send_message(
            embed=invalid_embed(f"Unknown color: **{color}**. Choose from Water Spirit Blue, Plum Blossom Pink, Lily White, Pumpkin Orange, Rose Red, Wisteria Purple, or Banana Yellow."),
            ephemeral=True
        )
        return

    await interaction.response.defer(ephemeral=False)
    create_user(interaction.user.id)

    cursor.execute("SELECT role_name FROM purchased_roles WHERE user_id=? AND LOWER(role_name)=LOWER(?)", (interaction.user.id, match))
    if not cursor.fetchone():
        await interaction.followup.send(
            embed=invalid_embed(f"You don't own **{match}**. Purchase it first with `/buycolor {match}`."),
            ephemeral=True
        )
        return

    for n, c, p in COLOR_ROLES:
        guild_role = discord.utils.get(interaction.guild.roles, name=n)
        if guild_role and guild_role in interaction.user.roles:
            await interaction.user.remove_roles(guild_role)

    guild_role = discord.utils.get(interaction.guild.roles, name=match)
    if not guild_role:
        role_color = get_color_role_color(match) or discord.Color.default()
        guild_role = await interaction.guild.create_role(name=match, color=role_color, reason="Equip auto-create")
    await interaction.user.add_roles(guild_role)

    tz = user_tz(interaction.user.id)
    now = datetime.now(tz).strftime("%d %b %Y, %I:%M %p")

    await interaction.followup.send(
        embed=discord.Embed(
            description=f"{interaction.user.mention}\nYou have successfully equipped **{match}** on {now}.",
            color=get_color_role_color(match) or GREEN
        )
    )


@bot.tree.command(name="rest")
@app_commands.describe()
async def rest(interaction: discord.Interaction):

    if channel_name(interaction.channel) != SHOP_CHANNEL_NAME:
        await interaction.response.send_message(
            embed=invalid_embed(f"This command only works in {channel_mention(interaction.guild, SHOP_CHANNEL_NAME)}"),
            ephemeral=True
        )
        return

    await interaction.response.defer(ephemeral=True)
    create_user(interaction.user.id)

    user = get_user(interaction.user.id)
    tz = user_tz(interaction.user.id)

    if not same_cycle(user[4], tz):
        await interaction.followup.send(
            embed=invalid_embed("You need to clock in and clock out first before activating a Rest Day Pass."),
            ephemeral=True
        )
        return

    if not same_cycle(user[5], tz):
        await interaction.followup.send(
            embed=invalid_embed("You need to clock out first before activating a Rest Day Pass."),
            ephemeral=True
        )
        return

    passes = user[7] or 0
    if passes < 1:
        await interaction.followup.send(
            embed=invalid_embed(f"You don't have any Rest Day Passes. Use `/buypass` in this channel to buy one."),
            ephemeral=True
        )
        return

    now_tz = datetime.now(tz)
    tomorrow = (now_tz + timedelta(days=1)).strftime("%Y-%m-%d")
    resume = (now_tz + timedelta(days=2)).strftime("%A, %d %B %Y")

    cursor.execute("UPDATE users SET rest_day_passes=rest_day_passes-1, rest_day_date=? WHERE user_id=?", (tomorrow, interaction.user.id))
    conn.commit()

    await interaction.followup.send(
        embed=discord.Embed(
            description=f"🪪 You activated a **Rest Day Card**!\n\nYour streak is preserved for tomorrow. Clock in again on **{resume}** to resume your streak, otherwise it will be broken.",
            color=GREEN
        ),
        ephemeral=True
    )


@bot.tree.command(name="buypass")
@app_commands.describe()
async def buypass(interaction: discord.Interaction):

    if channel_name(interaction.channel) != SHOP_CHANNEL_NAME:
        await interaction.response.send_message(
            embed=invalid_embed(f"This command only works in {channel_mention(interaction.guild, SHOP_CHANNEL_NAME)}"),
            ephemeral=True
        )
        return

    await interaction.response.defer(ephemeral=True)
    create_user(interaction.user.id)

    user = get_user(interaction.user.id)
    gold = user[3]
    price = 120

    if gold < price:
        await interaction.followup.send(
            embed=invalid_embed(f"A Rest Day Pass costs {price}{LUMIGOLD}. You only have {gold}{LUMIGOLD}."),
            ephemeral=True
        )
        return

    cursor.execute("UPDATE users SET lumigold=lumigold-?, rest_day_passes=rest_day_passes+1 WHERE user_id=?", (price, interaction.user.id))
    conn.commit()

    user = get_user(interaction.user.id)
    await interaction.followup.send(
        embed=discord.Embed(
            description=f"🪪 You bought a **Rest Day Pass** for {price}{LUMIGOLD}! You now have **{user[7]}** pass(es).\n\nUse `/rest` in this channel to activate your pass.\n🚨 The Rest Day Pass should be used one day before to take rest tomorrow.",
            color=GREEN
        ),
        ephemeral=True
    )


@bot.tree.command(name="bag")
async def bag(interaction: discord.Interaction):

    if channel_name(interaction.channel) != BAG_CHANNEL_NAME:
        await interaction.response.send_message(
            embed=invalid_embed(f"This command only works in {channel_mention(interaction.guild, BAG_CHANNEL_NAME)}"),
            ephemeral=True
        )
        return

    await interaction.response.defer(ephemeral=True)
    create_user(interaction.user.id)

    cursor.execute("SELECT DISTINCT role_name FROM purchased_roles WHERE user_id=?", (interaction.user.id,))
    color_roles = [row[0] for row in cursor.fetchall()]

    user = get_user(interaction.user.id)
    passes = user[7] or 0

    desc_parts = []

    if not color_roles and passes == 0:
        desc_parts.append("Your bag is empty. Visit the shop to buy something! 🛍️")
    else:
        if color_roles:
            desc_parts.append("**🎨 Color Roles**")
            for r in color_roles:
                role = discord.utils.get(interaction.guild.roles, name=r)
                desc_parts.append(f"• {role.mention if role else r}")
            desc_parts.append("")

        if passes > 0:
            desc_parts.append(f"**🌿 Rest Day Passes** — {passes}")

    await interaction.followup.send(
        embed=discord.Embed(
            title="🎒 Your Bag",
            description="\n".join(desc_parts),
            color=GREEN
        ),
        ephemeral=True
    )


class HostModal(ui.Modal, title="Host a Study Session"):
    app_name = ui.TextInput(label="App Name", placeholder="e.g. Forest, YPT, etc.", max_length=50)
    duration = ui.TextInput(label="Duration", placeholder="e.g. 1 hour / 45 min", max_length=50)
    start_time = ui.TextInput(label="Starting In", placeholder="e.g. 2 min / 5 minutes", max_length=50)
    link = ui.TextInput(label="Link", placeholder="Paste your room/lobby link here", max_length=200)

    async def on_submit(self, interaction: discord.Interaction):
        plant_channel = find_named_channel(interaction.guild, PLANT_TOGETHER_CHANNEL_NAME)
        if not plant_channel:
            await interaction.response.send_message(
                embed=invalid_embed(f"Channel {PLANT_TOGETHER_CHANNEL_NAME} not found."),
                ephemeral=True
            )
            return

        await interaction.response.defer()

        tz = user_tz(interaction.user.id)
        now = datetime.now(tz)
        match = re.search(r"(\d+)", self.start_time.value)
        if match:
            mins = int(match.group(1))
            start_at = now + timedelta(minutes=mins)
            time_str = start_at.strftime("%I:%M %p").lstrip("0")
        else:
            time_str = self.start_time.value

        embed = discord.Embed(
            title="🌿 New Study Session",
            description=(
                f"📱 **{self.app_name.value}**\n"
                f"⏰ {self.duration.value}\n"
                f"🕒 Starts in **{self.start_time.value}** • **{time_str}**\n\n"
                f"🔗 **Join Session:** {self.link.value}"
            ),
            color=GREEN
        )
        embed.set_footer(text=f"Happy studying! 🦋")
        await plant_channel.send(content=f"Hosted by {interaction.user.mention}", embed=embed, allowed_mentions=USER_ONLY_MENTIONS)


@bot.tree.command(name="host")
@app_commands.describe()
async def host(interaction: discord.Interaction):

    if channel_name(interaction.channel) != HOST_ROOM_CHANNEL_NAME:
        await interaction.response.send_message(
            embed=invalid_embed(f"This command only works in {channel_mention(interaction.guild, HOST_ROOM_CHANNEL_NAME)}"),
            ephemeral=True
        )
        return

    await interaction.response.send_modal(HostModal())


async def check_long_sessions():
    await bot.wait_until_ready()
    last_reminder = {}
    while not bot.is_closed():
        try:
            now = datetime.now(timezone.utc)
            cursor.execute("SELECT user_id, last_clockin FROM users WHERE last_clockin IS NOT NULL")
            rows = cursor.fetchall()
            for user_id, clockin_str in rows:
                if not clockin_str:
                    last_reminder.pop(user_id, None)
                    continue
                tz = user_tz(user_id)
                if not same_cycle(clockin_str, tz):
                    last_reminder.pop(user_id, None)
                    continue
                try:
                    clock_in_time = datetime.fromisoformat(clockin_str)
                    clock_in_time = clock_in_time.replace(tzinfo=timezone.utc).astimezone(tz)
                except ValueError:
                    continue

                cursor.execute("SELECT last_clockout FROM users WHERE user_id=?", (user_id,))
                row = cursor.fetchone()
                if row and row[0] and same_cycle(row[0], tz):
                    last_reminder.pop(user_id, None)
                    continue

                now_local = datetime.now(tz)
                elapsed = now_local - clock_in_time
                hours = int(elapsed.total_seconds() // 3600)
                if hours >= 7:
                    last = last_reminder.get(user_id)
                    if not last or (datetime.now(timezone.utc) - last).total_seconds() >= 3600:
                        for guild in bot.guilds:
                            channel = find_named_channel(guild, CLOCK_OUT_CHANNEL_NAME)
                            if channel:
                                member = guild.get_member(user_id)
                                if member:
                                    await channel.send(
                                        content=member.mention,
                                        embed=discord.Embed(
                                            description=f"⏰ It's been **{hours} hours** since you clocked in! Clock out in {channel_mention(guild, CLOCK_OUT_CHANNEL_NAME)}.",
                                            color=ORANGE
                                        ),
                                        allowed_mentions=USER_ONLY_MENTIONS
                                    )
                                    last_reminder[user_id] = datetime.now(timezone.utc)
                                    break
        except Exception:
            pass
        await asyncio.sleep(3600)


if not TOKEN:
    TOKEN = getpass.getpass("Paste your Discord bot token: ").strip()

if not TOKEN:
    raise RuntimeError("A Discord bot token is required to start Dr. Sprout.")

bot.run(TOKEN)
