

class ParseError(RuntimeError):
    """ Error parsing WikiHow page"""
    #: the hits of a search that could not read every result page
    results = ()


class UnsupportedLanguage(ValueError):
    """ Unsupported lang, see https://www.wikihow.com/wikiHow:Language-Projects"""