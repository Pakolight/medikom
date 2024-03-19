import re
class GetLink():

     def create_link(self, phone, username):
        if username == "None" or re.search("bot", str(username), re.IGNORECASE) or username == None:
            if '+' in phone:
                return f'https://t.me/{phone}'
            else:
                return f'https://t.me/+{phone}'
        else:
            return f'https://t.me/@{username}'
