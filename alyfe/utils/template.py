from django.core.mail import send_mail
from django.conf import settings

def send_email_template(receiver_mail, name, otp):
    subject = "Password Reset Request"
    message = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8" />
            <meta http-equiv="X-UA-Compatible" content="IE=edge" />
            <meta name="viewport" content="width=device-width, initial-scale=1.0" />
            <title>Password Reset</title>
            <style>
                @media screen and (min-width: 300px) and (max-width: 481px) {{
                    body {{
                        font-size: 15px !important;
                    }}
                    .message {{
                        font-size: 24px !important;
                    }}
                }}
                body {{
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                    font-family: "WorkSans", Arial, sans-serif;
                }}
                .wrapper {{
                    width: 100%;
                }}
                table {{
                    border-spacing: 0;
                }}
                .main {{
                    width: 100%;
                    max-width: 600px;
                    font-size: 18px;
                    background: linear-gradient(
                        to bottom,
                        #01989e 0%,
                        #01989e 50%,
                        #e5e5e5 50%,
                        #e5e5e5 100%
                    );
                    border-spacing: 0;
                }}
                .logo {{
                    text-align: center;
                }}
                .content {{
                    margin: 0 auto;
                    background-color: #fff;
                }}
                .footer {{
                    margin: 0 auto;
                }}
                p {{
                    margin: 0.6em 0;
                }}
            </style>
        </head>
        <body style="margin: 0; padding: 0; width: 100%">
            <center class="wrapper">
                <table class="main">
                    <tr>
                        <td>
                            <table width="100%" class="logo">
                                <tr>
                                    <td style="padding: 2% 0">
                                        <a href="#">
                                            <img
                                                src="https://alyfes3.s3.ap-southeast-2.amazonaws.com/logo.png"
                                                alt=""
                                                width="140px"
                                                style="max-width: 140px"
                                            />
                                        </a>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    <tr>
                        <td style="padding: 0">
                            <table width="90%" class="content">
                                <tr>
                                    <td style="text-align: center; padding: 4% 10%">
                                        
                                        <p style="font-size: 32px">Forgot your password?</p>
                                        <p>
                                            No worries. Use the OTP below to reset your password
                                            securely:
                                        </p>
                                        <p style="font-size: large">
                                            Your OTP: <span style="font-weight: 600">{otp}</span>
                                        </p>
                                        <p>This OTP is valid for the next 5 minutes.</p>
                                        <p>
                                            If you did not request a password reset, please contact us
                                            at support@alyfe.ai
                                        </p>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    <tr>
                        <td>
                            <table width="90%" class="footer">
                                <tr>
                                    <td style="padding: 3% 0; font-size: 15px">
                                        TM and © 2025 16 Raffles Quay, Singapore 048581 All
                                        rights reserved | privacy policy
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                </table>
            </center>
        </body>
        </html>
    """

    send_mail(
        subject=subject,
        message="",  # Ignored when "html_message" is provided
        from_email="mail@alyfe.ai",  # Use the verified email from settings
        recipient_list=[receiver_mail],
        html_message=message,  # Inject dynamic data
    )

def send_email_verification_template(receiver_mail, name, otp):
    subject = "Email Verification Request"
    message = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8" />
            <meta http-equiv="X-UA-Compatible" content="IE=edge" />
            <meta name="viewport" content="width=device-width, initial-scale=1.0" />
            <title>Email Verification</title>
            <style>
                @media screen and (min-width: 300px) and (max-width: 481px) {{
                    body {{
                        font-size: 15px !important;
                    }}
                    .message {{
                        font-size: 24px !important;
                    }}
                }}
                body {{
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                    font-family: "WorkSans", Arial, sans-serif;
                }}
                .wrapper {{
                    width: 100%;
                }}
                table {{
                    border-spacing: 0;
                }}
                .main {{
                    width: 100%;
                    max-width: 600px;
                    font-size: 18px;
                    background: linear-gradient(
                        to bottom,
                        #01989e 0%,
                        #01989e 50%,
                        #e5e5e5 50%,
                        #e5e5e5 100%
                    );
                    border-spacing: 0;
                }}
                .logo {{
                    text-align: center;
                }}
                .content {{
                    margin: 0 auto;
                    background-color: #fff;
                }}
                .footer {{
                    margin: 0 auto;
                }}
                p {{
                    margin: 0.6em 0;
                }}
            </style>
        </head>
        <body style="margin: 0; padding: 0; width: 100%">
            <center class="wrapper">
                <table class="main">
                    <tr>
                        <td>
                            <table width="100%" class="logo">
                                <tr>
                                    <td style="padding: 2% 0">
                                        <a href="#">
                                            <img
                                                src="https://alyfes3.s3.ap-southeast-2.amazonaws.com/logo.png"
                                                alt=""
                                                width="140px"
                                                style="max-width: 140px"
                                            />
                                        </a>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    <tr>
                        <td style="padding: 0">
                            <table width="90%" class="content">
                                <tr>
                                    <td style="text-align: center; padding: 4% 10%">
                                        
                                        <p style="font-size: 32px">Verify your email</p>
                                        <p>
                                            Please verify your email to benefit from all the features on
                                            Alyfe. Enter the below code to verify your email address:
                                        </p>
                                        <p style="font-size: 22px; font-weight: 600">{otp}</p>
                                        <p>If you did not request this OTP, please ignore it.</p>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    <tr>
                        <td>
                            <table width="90%" class="footer">
                                <tr>
                                    <td style="padding: 3% 0; font-size: 15px">
                                        TM and © 2025 16 Raffles Quay, Singapore 048581 All
                                        rights reserved | privacy policy
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                </table>
            </center>
        </body>
        </html>
    """

    send_mail(
        subject=subject,
        message="", 
        from_email="mail@alyfe.ai",  
        recipient_list=[receiver_mail],
        html_message=message 
    )

def send_invite_template(receiver_mail, name, invite_link):
    subject = "You're Invited to Join Alyfe!"
    message = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8" />
            <meta http-equiv="X-UA-Compatible" content="IE=edge" />
            <meta name="viewport" content="width=device-width, initial-scale=1.0" />
            <title>Invitation</title>
            <style>
                @media screen and (min-width: 300px) and (max-width: 481px) {{
                    body {{
                        font-size: 15px !important;
                    }}
                    .message {{
                        font-size: 24px !important;
                    }}
                }}
                body {{
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                    font-family: "WorkSans", Arial, sans-serif;
                }}
                .wrapper {{
                    width: 100%;
                }}
                table {{
                    border-spacing: 0;
                }}
                .main {{
                    width: 100%;
                    max-width: 600px;
                    font-size: 18px;
                    background: linear-gradient(
                        to bottom,
                        #01989e 0%,
                        #01989e 50%,
                        #e5e5e5 50%,
                        #e5e5e5 100%
                    );
                    border-spacing: 0;
                }}
                .logo {{
                    text-align: center;
                }}
                .content {{
                    margin: 0 auto;
                    background-color: #fff;
                }}
                .footer {{
                    margin: 0 auto;
                }}
                p {{
                    margin: 0.6em 0;
                }}
            </style>
        </head>
        <body style="margin: 0; padding: 0; width: 100%">
            <center class="wrapper">
                <table class="main">
                    <tr>
                        <td>
                            <table width="100%" class="logo">
                                <tr>
                                    <td style="padding: 2% 0">
                                        <a href="#">
                                            <img
                                                src="https://alyfes3.s3.ap-southeast-2.amazonaws.com/logo.png"
                                                alt=""
                                                width="140px"
                                                style="max-width: 140px"
                                            />
                                        </a>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    <tr>
                        <td style="padding: 0">
                            <table width="90%" class="content">
                                <tr>
                                    <td style="padding: 4% 10%">
                                        <p style="font-size: 32px">Hi,</p>
                                        <p>
                                            {name} has invited you to join Alyfe! An app where you can
                                            share memories with your family and loved ones.
                                        </p>
                                        <p>
                                            Click the link below to download the app and accept the
                                            invitation:
                                        </p>
                                        <div style="text-align: center">
                                            <a href="{invite_link}">
                                            <img
                                                style="margin-top: 12px"
                                                src="https://alyfes3.s3.ap-southeast-2.amazonaws.com/appStore+(1).png"
                                                alt=""
                                                width="150px"
                                            />
                                            </a>
                                        </div>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    <tr>
                        <td>
                            <table width="90%" class="footer">
                                <tr>
                                    <td style="padding: 3% 0; font-size: 15px">
                                        TM and © 2025 16 Raffles Quay, Singapore 048581 All
                                        rights reserved | privacy policy
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                </table>
            </center>
        </body>
        </html>
    """

    send_mail(
        subject=subject,
        message="You have been invited to join Alyfe! Click the link to accept the invitation: {invite_link}".format(invite_link=invite_link), 
        from_email="mail@alyfe.ai", 
        recipient_list=[receiver_mail],
        html_message=message, 
    )
