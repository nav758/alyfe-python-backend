from django.core.mail import send_mail
from django.conf import settings

def send_email_template(receiver_mail, name, otp):
    subject = "Password Reset Request"
    message = """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8" />
            <meta http-equiv="X-UA-Compatible" content="IE=edge" />
            <meta name="viewport" content="width=device-width, initial-scale=1.0" />
            <title>Document</title>
            <style>
            @media screen and (min-width: 300px) and (max-width: 481px) {{
                body {{
                    font-size: 15px !important;
                }}
                .message {{
                    font-size: 24px !important;
                }}
            }}
            @font-face {{
                font-family: "WorkSans";
                font-style: normal;
                font-weight: normal;
                src: url("assets/font/WorkSans.ttf");
            }}
            body {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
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
                font-family: "WorkSans";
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
            .two-columns {{
                text-align: center;
                display: flex;
            }}
            .two-columns .column {{
                width: 100%;
                max-width: 270px;
                display: inline-block;
            }}
            .column.copyright {{
                text-align: left;
            }}
            .column.social-icons {{
                text-align: right;
                display: inline-table;
            }}
            .logo {{
                text-align: center;
            }}
            .content,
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
                                                alt="logo"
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
                            <table
                                width="90%"
                                style="background-color: #fff"
                                class="content"
                                style="border-spacing: 0"
                            >
                                <tr>
                                    <td style="text-align: center; padding: 4% 10%">
                                        <img
                                            src="https://alyfes3.s3.ap-southeast-2.amazonaws.com/lock.png"
                                            alt="lock"
                                            width="100"
                                            style="max-width: 100px"
                                        />
                                        <p style="font-size: 32px">
                                            Hi <span style="font-weight: 700; text-transform: uppercase">{name}</span>,
                                        </p>
                                        <p style="font-size: 28px" class="message">
                                            There was a request to change your password!
                                        </p>
                                        <p>
                                            If you did not make this request then please ignore this
                                            email.
                                        </p>
                                        <div>Your OTP is <strong>{otp}</strong></div>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    <tr>
                        <td>
                            <table width="90%" class="footer">
                                <tr>
                                    <td class="two-columns" style="padding: 3% 0">
                                        <table class="column copyright">
                                            <tr>
                                                <td style="padding: 0">
                                                    Copyright (c) 2025,<br />
                                                    <span style="font-weight: 700">Alyfe</span>
                                                </td>
                                            </tr>
                                        </table>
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
        html_message=message.format(name=name, otp=otp),  
    )

def send_email_verification_template(receiver_mail, name, otp):
    subject = "Email Verification Request"
    message = """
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
            @font-face {{
                font-family: "WorkSans";
                font-style: normal;
                font-weight: normal;
                src: url("assets/font/WorkSans.ttf");
            }}
            body {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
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
                font-family: "WorkSans";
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
            .two-columns {{
                text-align: center;
                display: flex;
            }}
            .two-columns .column {{
                width: 100%;
                max-width: 270px;
                display: inline-block;
            }}
            .column.copyright {{
                text-align: left;
            }}
            .column.social-icons {{
                text-align: right;
                display: inline-table;
            }}
            .logo {{
                text-align: center;
            }}
            .content,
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
                                                alt="logo"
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
                            <table
                                width="90%"
                                style="background-color: #fff"
                                class="content"
                                style="border-spacing: 0"
                            >
                                <tr>
                                    <td style="text-align: center; padding: 4% 10%">
                                        <img
                                            src="https://alyfes3.s3.ap-southeast-2.amazonaws.com/icons8-email-100.png"
                                            alt="lock"
                                            width="100"
                                            style="max-width: 100px"
                                        />
                                        <p style="font-size: 32px">
                                            Hi <span style="font-weight: 700; text-transform: uppercase">{name}</span>,
                                        </p>
                                        <p style="font-size: 28px" class="message">
                                            Welcome to Alyfe! Please verify your email address.
                                        </p>
                                        <p>
                                            Use the OTP below to verify your email address:
                                        </p>
                                        <div>Your OTP is <strong>{otp}</strong></div>
                                        <p>
                                            If you did not sign up for Alyfe, please ignore this email.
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
                                    <td class="two-columns" style="padding: 3% 0">
                                        <table class="column copyright">
                                            <tr>
                                                <td style="padding: 0">
                                                    Copyright (c) 2025,<br />
                                                    <span style="font-weight: 700">Alyfe</span>
                                                </td>
                                            </tr>
                                        </table>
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
        html_message=message.format(name=name, otp=otp),  # Inject dynamic data
    )

def send_invite_template(receiver_mail, name, invite_link):
    subject = "You're Invited to Join Alyfe!"
    message = """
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
            @font-face {{
                font-family: "WorkSans";
                font-style: normal;
                font-weight: normal;
                src: url("assets/font/WorkSans.ttf");
            }}
            body {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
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
                font-family: "WorkSans";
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
            .two-columns {{
                text-align: center;
                display: flex;
            }}
            .two-columns .column {{
                width: 100%;
                max-width: 270px;
                display: inline-block;
            }}
            .column.copyright {{
                text-align: left;
            }}
            .column.social-icons {{
                text-align: right;
                display: inline-table;
            }}
            .logo {{
                text-align: center;
            }}
            .content,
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
                                                alt="logo"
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
                            <table
                                width="90%"
                                style="background-color: #fff"
                                class="content"
                                style="border-spacing: 0"
                            >
                                <tr>
                                    <td style="text-align: center; padding: 4% 10%">
                                        <img
                                            src="https://alyfes3.s3.ap-southeast-2.amazonaws.com/invite.png"
                                            alt="invite"
                                            width="100"
                                            style="max-width: 100px"
                                        />
                                        <p style="font-size: 32px">
                                            Hi <span style="font-weight: 700; text-transform: uppercase">{name}</span>,
                                        </p>
                                        <p style="font-size: 28px" class="message">
                                            You're invited to join Alyfe!
                                        </p>
                                        <p>
                                            Click the link below to accept the invitation and join us:
                                        </p>
                                        <a
                                            href="{invite_link}"
                                            style="
                                                display: inline-block;
                                                padding: 10px 20px;
                                                font-size: 18px;
                                                color: #fff;
                                                background-color: #01989e;
                                                text-decoration: none;
                                                border-radius: 5px;
                                                margin-top: 10px;
                                            "
                                        >
                                            Download Alyfe
                                        </a>
                                        <p style="margin-top: 20px;">
                                            If you did not expect this invitation, you can safely ignore this email.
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
                                    <td class="two-columns" style="padding: 3% 0">
                                        <table class="column copyright">
                                            <tr>
                                                <td style="padding: 0">
                                                    Copyright (c) 2025,<br />
                                                    <span style="font-weight: 700">Alyfe</span>
                                                </td>
                                            </tr>
                                        </table>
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
        html_message=message.format(name=name, invite_link=invite_link),  # Inject dynamic data
    )
