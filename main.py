import os
import logging
from dotenv import load_dotenv
import aiohttp
from aiohttp import web
from wecom_sdk.crypto import Crypto
from wecom_sdk.handler import WeComHandler
from wecom_sdk.message import WeComMessage, MessageType
from schemas import RideHailingRequest, CommuteRequest
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from typing import Union

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)

# WeCom credentials
WECOM_CORP_ID = os.getenv("WECOM_CORP_ID")
WECOM_CORP_SECRET = os.getenv("WECOM_CORP_SECRET")
WECOM_AGENT_ID = int(os.getenv("WECOM_AGENT_ID"))
WECOM_TOKEN = os.getenv("WECOM_TOKEN")
WECOM_AES_KEY = os.getenv("WECOM_AES_KEY")
LLM_API_KEY = os.getenv("LLM_API_KEY")


# Initialize WeCom crypto
crypto = Crypto(WECOM_TOKEN, WECOM_AES_KEY, WECOM_CORP_ID)


async def handle_text_message(content: str):
    """Handles text messages by extracting information using an LLM."""
    try:
        # Initialize the language model
        llm = ChatOpenAI(api_key=LLM_API_KEY)

        # Create a prompt template
        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are an expert at extracting information from user messages. "
                    "Your task is to identify whether the user wants to create a 'ride_hailing' or 'commute' request "
                    "and extract the necessary information to fill the corresponding form.",
                ),
                ("human", "{user_message}"),
            ]
        )

        # Create the extraction chain
        extraction_chain = prompt | llm.with_structured_output(
            Union[RideHailingRequest, CommuteRequest]
        )

        # Run the chain
        extracted_data = await extraction_chain.ainvoke({"user_message": content})

        # Log the extracted data
        logging.info(f"Extracted data: {extracted_data}")

        # In the next step, we will send this data to the server.
        await send_partner_request(extracted_data)

    except Exception as e:
        logging.error(f"Error processing message with LLM: {e}")


async def send_partner_request(data: Union[RideHailingRequest, CommuteRequest]):
    """Sends the extracted data to the partner request server."""
    try:
        server_url = f"{os.getenv('SERVER_BASE_URL')}/partner_request"
        headers = {"Content-Type": "application/json"}

        async with aiohttp.ClientSession() as session:
            async with session.post(server_url, json=data.model_dump(), headers=headers) as response:
                if response.status == 200:
                    logging.info("Partner request sent successfully.")
                else:
                    logging.error(f"Failed to send partner request. Status: {response.status}, Response: {await response.text()}")
    except Exception as e:
        logging.error(f"Error sending partner request: {e}")


async def handle_wecom_message(request):
    """Handles incoming WeCom messages."""
    try:
        # Get query parameters
        msg_signature = request.query.get("msg_signature")
        timestamp = request.query.get("timestamp")
        nonce = request.query.get("nonce")

        if not all([msg_signature, timestamp, nonce]):
            logging.error("Missing query parameters")
            return web.Response(text="Missing query parameters", status=400)

        # Handle verification requests
        if request.method == "GET":
            echostr = request.query.get("echostr")
            if not echostr:
                return web.Response(text="Missing echostr", status=400)

            decrypted_echostr = crypto.decrypt_echostr(
                msg_signature, timestamp, nonce, echostr
            )
            return web.Response(text=decrypted_echostr)

        # Handle message posts
        if request.method == "POST":
            data = await request.read()
            message = crypto.decrypt_message(
                msg_signature, timestamp, nonce, data
            )

            # Log the message for now
            logging.info(f"Received message: {message}")

            # Create a WeComMessage object
            wecom_message = WeComMessage(message)

            if wecom_message.msg_type == MessageType.TEXT:
                # In the next steps, we will add the LLM logic here.
                # For now, we'll just log the text content.
                logging.info(f"Message content: {wecom_message.content}")
                await handle_text_message(wecom_message.content)

            return web.Response(text="success")

    except Exception as e:
        logging.error(f"Error handling WeCom message: {e}")
        return web.Response(text="Internal Server Error", status=500)


app = web.Application()
app.router.add_route("*", "/wecom/message", handle_wecom_message)

if __name__ == "__main__":
    web.run_app(app, port=8080)
