from dotenv import load_dotenv
import os

load_dotenv()
print("Discord token loaded:", bool(os.getenv("DISCORD_TOKEN")))
