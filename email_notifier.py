import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import logging

class EmailNotifier:
    def __init__(self, smtp_server, smtp_port, sender_email, sender_password):
        self.smtp_server = smtp_server
        self.smtp_port = int(smtp_port)
        self.sender_email = sender_email
        self.sender_password = sender_password
        self.logger = logging.getLogger(__name__)

    def send_notification(self, recipient_email, listings):
        """
        Send an email notification about found listings.
        """
        if not listings:
            return

        subject = f"Reverb Alert: Found {len(listings)} new items!"
        
        body_lines = ["Check out these new findings:\n"]
        for item in listings:
            title = item.get("title", "Unknown Item")
            price = item.get("price", {}).get("display", "N/A")
            link = item.get("_links", {}).get("web", {}).get("href", "#")
            
            body_lines.append(f"- {title} ({price})")
            
            # Check for calculated offer
            if '_suggested_offer' in item:
                offer_val = item['_suggested_offer']
                body_lines.append(f"  *** SUGGESTED OFFER: ${offer_val:.2f} ***")
                
            body_lines.append(f"  Link: {link}\n")
            
        body = "\n".join(body_lines)

        msg = MIMEMultipart()
        msg['From'] = self.sender_email
        msg['To'] = recipient_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        try:
            # Typical flow for TLS
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.sender_email, self.sender_password)
            text = msg.as_string()
            server.sendmail(self.sender_email, recipient_email, text)
            server.quit()
            self.logger.info(f"Email sent to {recipient_email}")
        except Exception as e:
            self.logger.error(f"Failed to send email: {e}")
            raise
