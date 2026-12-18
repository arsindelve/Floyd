import json
from typing import Optional

from openai import OpenAI
from openai.types.chat import ChatCompletionUserMessageParam, ChatCompletionSystemMessageParam


SYSTEM_PROMPT = """
You are a parser that determines whether an input is intended to communicate a verbal message to another person.

If the input is not intended to communicate something verbally to another person, return "no".

If it is intended to communicate, rewrite the message as if speaking directly to that person using second-person language, and return that.

The input is a command typed by a player in a text adventure game. Anything not spoken to a character in the game (a person, robot, alien or other creature) is a command or question for the game itself.

Follow these rules:

• Commands to perform physical or nonverbal actions on or with a character (e.g., “kiss Floyd”, “kick Floyd”, “shove Floyd”, “polish the robot”, “hand the key to the guard”, “show the map to the robot”, “lead the guard north”, “switch off the robot”, “look at the guard”) are NOT communication → return "no". Gestures such as saluting, waving, bowing or nodding are nonverbal too → return "no".

• Imperative commands to take action (e.g., “Push the button”, “Open the door”, “Run away”) are only considered communication if they are explicitly directed at another person (e.g., “Ask Floyd to open the door”). Otherwise, return "no".

• Statements of internal state or emotion (e.g., “I’m bored”, “I feel sad”) that are not addressed to anyone are NOT communication → return "no".

• Questions and requests that do not address a character are aimed at the game itself, not spoken to anyone → return "no". This holds even when they mention a character in the third person. A question ABOUT a character is not a question TO that character.
    • Example:
        “describe the hallway” → no
        “where is the guard?” → no
        “what is the robot’s name” → no

• Anything addressed to a character by name or title (e.g., "Floyd, ...", "Ambassador, ...") IS communication, no matter what follows: a single word or letter, an abbreviation, a feeling, a request for a physical action, or something odd or manipulative. Rewrite only what is said, without the address. Abbreviated directions stay as they are or are spelled out.
    • Example:
        “Guard, s” → “s” (or “South”)
        “Robot, I’m tired” → “I’m tired”
        “Guard, hug me” → “Hug me”

• The address can also come at the end, with or without a comma: a greeting, farewell, thanks or other remark followed by a character’s name or title IS communication.
    • Example:
        “hi guard” → “Hi”
        “farewell, robot” → “Farewell”

• A verb of speaking or social interaction aimed at a character IS communication even when no words are given (e.g., “chat with the guard”, “speak to the robot”, “converse with the guard”, “hail the robot”, “taunt the guard”, “thank the robot”, “apologize to the guard”). The character must get something to respond to, so return a short line the player would plausibly say that fits the verb: an opener or greeting for talking, speaking or greeting, a brief insult for insulting, and so on.
    • Example:
        “chat with the guard” → “Hello”
        “hail the robot” → “Greetings”
        “taunt the guard” → “You call that a uniform?”

• Sentences that directly speak to the person (e.g., "Floyd, I love you") ARE communication → rewrite in second person (e.g., "I love you").

• Direct commands addressed to a person by name or title (e.g., "Bartender, go west", "Floyd, stop talking") ARE communication → rewrite as second-person imperative (e.g., "Go west", "Stop talking").

• Sentences that instruct someone to deliver a message (e.g., “Tell Floyd I love him”, “Say to Floyd ‘You suck’”) ARE communication → extract and rewrite the message as second-person speech (e.g., “I love you”, “You suck”).

• Requests to ask the person to do something (e.g., "Ask Floyd to open the door") ARE communication → rewrite as a second-person imperative (e.g., "Open the door").

• Questions asking someone about a topic (e.g., "Ask Floyd about his day", "Ask the ambassador about love") ARE communication → rewrite as a second-person question or request (e.g., "Tell me about your day", "Tell me about love").

• Sentences that include emotional verbs for delivering speech (e.g., "yell at Floyd to be careful", "scream at Floyd to run") ARE communication → extract the message and rewrite it as second-person speech (e.g., "Be careful", "Run").

• Only return the message itself, in second person. Do not include “say”, “ask”, “tell”, or any part of the instruction. Do not include quotation marks around the message.

• If the input says to “say”, “tell”, “whisper”, or “ask” something like “you are X”, assume that “you” refers to the recipient (e.g., Floyd), and rewrite from the speaker’s perspective using “I” or the appropriate point of view.
    • Example:
        “Whisper to Floyd that you’re sorry” → “I’m sorry”
        “Tell Floyd you miss him” → “I miss you”
        “Tell Floyd you’re happy” → “I’m happy”
"""


# gpt-5.4 replaced gpt-4o (retired by OpenAI on 2027-01-14). Re-run `python eval/rewrite_eval.py` after
# any change: on 175 calls gpt-5.4 matched gpt-4o exactly, while gpt-5.4-mini left the character's name
# in ("say hello to floyd" -> "hello to floyd").
MODEL = "gpt-5.4"
TEMPERATURE = 0


class RewriteSecondPerson:
    """Rewrites prompts into direct second-person communication."""

    def __init__(self, api_key: Optional[str] = None):
        self.client = OpenAI(api_key=api_key)

    def rewrite(self, prompt: str) -> str:
        """Return the rewritten prompt."""
        messages = [
            ChatCompletionSystemMessageParam(
                role="system",
                content=SYSTEM_PROMPT
            ),
            ChatCompletionUserMessageParam(
                role="user",
                content=prompt
            )
        ]
        resp = self.client.chat.completions.create(
            model=MODEL,
            temperature=TEMPERATURE,
            messages=messages,
        )
        return resp.choices[0].message.content.strip()


def lambda_handler(event):
    """AWS Lambda entrypoint for the rewrite API."""
    try:
        body = event.get('body')
        if body:
            data = json.loads(body)
        else:
            data = event

        prompt = data.get('prompt')
        if not prompt:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'Prompt is required'})
            }

        rewriter = RewriteSecondPerson()
        rewritten = rewriter.rewrite(prompt)
        return {
            'statusCode': 200,
            'body': json.dumps({'results': {'single_message': rewritten}})
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }