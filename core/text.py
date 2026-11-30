ACCENTED = "áàäâéèëêíìïîóòöôúùüûñ"
PLAIN = "aaaaeeeeiiiioooouuuun"


def normalize(text):
    result = ""
    for character in str(text).lower():
        position = ACCENTED.find(character)
        if position >= 0:
            result += PLAIN[position]
        else:
            result += character
    return " ".join(result.split())


def normalize_cp(value):
    text = str(value).strip()
    if not (text.isascii() and text.isdigit()) or len(text) > 5:
        return None
    return text.zfill(5)
