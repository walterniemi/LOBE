import unittest
from pathlib import Path
from review_forge import jobs

class Tests(unittest.TestCase):
    def test_game_order(self):
        g=dict(white=False,plies=80,result='1-0',points=0,cause='board_supported')
        h=dict(g,white=True,points=1)
        r=jobs({(1,'V'):(Path('pair'),[g,h])},lambda _: 'hash')
        self.assertEqual([(j['color'],j['game']) for j in r],[('black',1),('white',2)])
        self.assertEqual(r[0]['pgn'],str(Path('pair/games.pgn')))
        self.assertEqual(r[1]['points'],1)
    def test_invalid_pair(self):
        with self.assertRaises(ValueError):jobs({(1,'V'):(Path('pair'),[dict(white=True)]*2)},lambda _: 'hash')
    def test_empty(self):
        self.assertEqual(jobs({},lambda _: 'hash'),[])

if __name__=='__main__':unittest.main()
