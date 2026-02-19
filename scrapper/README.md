# GGSIPU Result Scraper

एक web application जो GGSIPU (Guru Gobind Singh Indraprastha University) के students को अपने result directly देखने में मदद करता है।

## Features

- 🔐 Secure login with captcha verification
- 📊 Clean and modern UI
- 🎯 Direct result viewing without navigating to university portal
- 📱 Responsive design
- ⚡ Fast and efficient

## Installation

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 2: Run the Application

```bash
python app.py
```

Application `http://localhost:5000` पर run होगी।

## Usage

1. Browser में `http://localhost:5000` खोलें
2. अपना Enrollment Number/Username enter करें
3. Password enter करें
4. Captcha solve करें (refresh button से captcha reload कर सकते हैं)
5. "View Result" button click करें
6. आपका result display हो जाएगा

## How It Works

1. **Captcha Loading**: Application university portal से captcha image fetch करती है
2. **Session Management**: Requests library session management के लिए use होती है
3. **Form Submission**: User credentials portal को submit की जाती हैं
4. **Result Extraction**: BeautifulSoup से result page को parse किया जाता है
5. **Display**: Parsed data user को clean format में show होता है

## Technical Stack

- **Backend**: Flask (Python)
- **Web Scraping**: Requests + BeautifulSoup4
- **Frontend**: HTML, CSS, JavaScript
- **Session Handling**: Flask Sessions + Requests Sessions

## Security Notes

⚠️ **Important**:
- Credentials server पर store नहीं होते
- सिर्फ temporary session के लिए use होते हैं
- Secure connection के लिए HTTPS recommended है production में

## Troubleshooting

### Captcha not loading
- Check internet connection
- University portal down हो सकता है
- Firewall settings check करें

### Login failed
- Credentials verify करें
- Captcha correctly enter करें
- University portal accessible है check करें

## Future Enhancements

- [ ] Multi-semester result viewing
- [ ] Result download as PDF
- [ ] Grade calculation
- [ ] Result comparison
- [ ] Email notifications

## Disclaimer

यह tool सिर्फ educational purposes के लिए है। University के terms of service को follow करें।

## License

MIT License

## Deploy to Render

Simple steps to deploy this project to Render (supports `render.yaml` in repo):

- Commit and push the changes to your repository:

```bash
git add scrapper/requirements.txt scrapper/Procfile scrapper/app.py scrapper/render.yaml scrapper/README.md
git commit -m "Prepare scrapper for Render: add gunicorn, Procfile and render.yaml"
git push
```

- Option A — use `render.yaml` (recommended):
	- Render will read `scrapper/render.yaml` and create a Web Service automatically when you connect the repo.
	- Set the `SECRET_KEY` env var in Render dashboard secrets (do NOT store production secrets in the repo).

- Option B — create a Web Service manually on Render:
	- Create a new **Web Service** and connect your Git repo.
	- Set **Root Directory** to `scrapper`.
	- Build Command: `pip install -r requirements.txt`
	- Start Command: `gunicorn app:app`
	- Add environment variable `SECRET_KEY` with a secure value.

Notes:
- `Procfile` is provided for compatibility, and `gunicorn` is added to `requirements.txt`.
- For local testing use:
```bash
python -m venv venv
venv\Scripts\activate
pip install -r scrapper/requirements.txt
cd scrapper
gunicorn app:app
# or for debugging: python app.py
```
