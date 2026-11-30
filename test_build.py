from build import order, title

assert order(['b2.png', 'a10.png', 'a2.png', 'new.png', 'pin.png'], ['pin.png'], {'new.png': 5}) == \
    ['pin.png', 'new.png', 'a2.png', 'a10.png', 'b2.png']
assert order(['p1.jpg', 'p.jpg'], [], {}) == ['p.jpg', 'p1.jpg']
assert title('TheFinalsLogo+Twitch pack') == 'The Finals Logo Twitch pack'
assert title('ChessHKpost10') == 'Chess HKpost 10'
assert title('логотип_для-кафе') == 'Логотип для кафе'
print('ok')
