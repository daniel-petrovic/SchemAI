import pyparsing as pp

LPAR = pp.Literal("(").suppress()
RPAR = pp.Literal(")").suppress()

number = pp.pyparsing_common.number
string_quoted = pp.QuotedString('"', escChar="\\")
sym = pp.Word(pp.alphanums + "_:.#/*+-")
identifier = sym | string_quoted
value = number | identifier

sexpr = pp.Forward()
sexpr_list = pp.Group(LPAR + pp.ZeroOrMore(sexpr) + RPAR)
sexpr << (sexpr_list | value)


def parse(text: str) -> list:
    result = sexpr.parseString(text, parseAll=True)
    return result.asList()
