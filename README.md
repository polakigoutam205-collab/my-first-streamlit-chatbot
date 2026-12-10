# 🤖 Nexa AI — Streamlit Chatbot

My first mini project built using **Python, Streamlit, Groq AI, and Firebase**. Nexa AI is a chatbot project designed to provide an interactive AI chat experience while exploring AI integration, backend development, and cloud storage.

## ✨ Features

- 💬 AI-powered conversations using supported AI models through the Groq API.
- 🖥️ Interactive user interface built with Streamlit.
- ☁️ Firebase Cloud Firestore integration for chat history and user data, when configured.
- 🔐 Authentication features, depending on the application configuration.
- 💾 Local data and backup support, where implemented.
- 📌 Chat history management, including search, pin, rename, archive, download, and delete, where implemented.
- 🎤 Voice input and file attachments, where supported by the current implementation.
- ⚙️ AI settings for model selection, creativity, reply length, and answer style, where available.
- 🎨 Custom interface styling using CSS.

*Note: Available features depend on the current code, API access, and Firebase configuration.*

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python | Application logic |
| Streamlit | User interface |
| Groq API | AI model integration |
| Firebase Admin SDK | Backend integration |
| Cloud Firestore | Cloud database |
| Git and GitHub | Version control and project sharing |

## 📁 Project Structure

```text
my-first-streamlit-chatbot/
├── app.py
├── requirements.txt
├── .gitignore
└── README.md
```

`firebase_backend.py` can also be included if it is part of the application and contains no credentials or private information.

**Security:** Never upload service-account credentials, API keys, passwords, private configuration files, or personal data to a public repository.

## 🚀 Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/polakigoutam205-collab/my-first-streamlit-chatbot.git
cd my-first-streamlit-chatbot
```

### 2. Install dependencies

Make sure Python is installed, then run:

```bash
python -m pip install -r requirements.txt
```

### 3. Configure your API key

If the application reads the Groq API key from Streamlit secrets, create this file on your computer:

`.streamlit/secrets.toml`

Add your own key:

```toml
GROQ_API_KEY = "your_groq_api_key"
```

Replace the example value with your actual key locally. **Never upload this file or publish your real API key.**

### 4. Configure Firebase (if required)

If your application uses Firebase:

1. Create a project in the Firebase Console.
2. Enable Cloud Firestore if the application requires it.
3. Configure the Firebase Admin SDK using secure credentials.
4. Keep service-account credentials outside the public repository.
5. Configure appropriate database access and security controls.

Never commit `firebase-service-account.json` or any other file containing private credentials.

### 5. Run the application

```bash
streamlit run app.py
```

Open the local URL shown in your terminal to use the application.

*Setup steps may need adjustment to match the current source code and configuration.*

## 🔐 Security Guidelines

- Never commit API keys, passwords, or service-account credentials.
- Never upload `.streamlit/secrets.toml`, `.env` files containing secrets, or private configuration files.
- Review `.gitignore` before uploading files.
- Check all source files for hardcoded credentials.
- Do not publish private user data, database exports, or local backups.
- If a secret is accidentally published, revoke or rotate it immediately. Deleting the file in a later commit does not remove it from Git history.

## 📚 What I Am Learning

- Python programming and problem-solving.
- Building interactive applications with Streamlit.
- Connecting AI APIs to Python applications.
- Understanding backend development and Firebase.
- Using Git and GitHub to manage projects.
- Improving code quality through practice and testing.

## 🔮 Future Improvements

- Improve error handling and input validation.
- Enhance the user interface and accessibility.
- Add more testing and documentation.
- Improve authentication and secure data handling.
- Continue learning and adding features.

---

**Built as my first mini project while learning Python, Streamlit, AI integration, Firebase, and GitHub.**

