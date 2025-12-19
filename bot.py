import os
from dotenv import load_dotenv
import discord
from discord.ext import commands
import google.generativeai as genai

# Load env vars
load_dotenv()
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Configure Gemini
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-2.5-pro")

# Intents (basic)
intents = discord.Intents.default()
intents.message_content = True


bot = commands.Bot(command_prefix="/", intents=intents)


# Tracks which users have started a repost session
pending_reposts = {}

@bot.command(name="repoststart")
async def repoststart(ctx):
    """Start a repurposing session."""
    pending_reposts[ctx.author.id] = True
    await ctx.send(
        "Okay! Now paste your blog content in **one message** (it can be multi-line). "
        "When you're done, send it and I'll repurpose it."
    )


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")

@bot.command(name="ping")
async def ping(ctx):
    await ctx.send("Bot is alive!")




@bot.command(name="repost")
async def repost(ctx, *, content: str = ""):
    """Repurpose a blog snippet into multiple formats."""

    # Guard: empty or too-short input
    if len(content.strip()) < 40:
        await ctx.send(
            "Usage:\n"
            "`/repost <paste 1-3 paragraphs from your blog>`\n"
            "Example:\n"
            "`/repost I used to struggle with creating content...`"
        )
        return
    
    await ctx.send("Repurposing content...")

    prompt = f"""
You are a professional content repurposing expert.

INPUT:
{content}

OUTPUT: Generate EXACTLY these 4 formats:

[LINKEDIN POST]
- Hook: 1 compelling opening line
- Body: 2-3 short paragraphs (professional, conversational)
- Insights: 4-5 punchy bullet points with key takeaways
- CTA: 1 clear call-to-action (link/comment/engage)
Total: ~300 words max

[TWITTER THREAD]
- Count: 6-9 numbered tweets (format: "1/ ...", "2/ ..." etc)
- Length: Each tweet ≤ 260 characters
- Style: Punchy, scannable, actionable
- Purpose: Build interest → drive to blog
- Spacing: Use blank line between tweets

[EMAIL SNIPPET]
- Subject Line: Concise, curiosity-driven (50 chars max)
- Intro: 2-3 sentences teasing the value
- Preview: 1-line preview of main benefit
- Style: Brief, newsletter-friendly
Total: ~60-80 words

[TWITTER GEMS]
- Count: 3-4 standalone tweets
- Length: Each ≤ 280 characters
- Purpose: Bite-sized wisdom (no "read more" needed)
- Tone: Authoritative yet approachable

CRITICAL:
- Preserve original meaning and context
- Match each format's native tone/style
- All copy must be ready to publish immediately
- No explanations, headers, or meta-commentary
- Do not add any extra sections or commentary outside [LINKEDIN POST], [TWITTER THREAD], [EMAIL SNIPPET], [TWITTER GEMS].


Format output exactly as shown above with [SECTION] headers.
"""

    try:
        response = model.generate_content(prompt)
        text = response.text

        # Discord 2000-char limit safety
        if len(text) <= 1900:
            await ctx.send(text)
        else:
            # Fallback: split by 1900 chars, no fancy section logic
            for i in range(0, len(text), 1900):
                await ctx.send(text[i:i+1900])

    except Exception as e:
        await ctx.send(f"Error while repurposing: {e}")


@bot.event
async def on_message(message):
    # Let commands still work
    await bot.process_commands(message)

    # Ignore bot messages
    if message.author.bot:
        return

    user_id = message.author.id

    # If user is in 'pending_reposts', treat their next message as blog content
    if user_id in pending_reposts:
        del pending_reposts[user_id]  # clear flag

        content = message.content.strip()

        # Reuse repost logic by calling command function directly
        ctx = await bot.get_context(message)
        await repost(ctx, content=content)

bot.run(DISCORD_TOKEN)
