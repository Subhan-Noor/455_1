# CMPUT 455 Assignment 1 starter code
# Implement the specified commands to complete the assignment
# Full assignment specification on Canvas

import sys
import numpy as np

class CommandInterface:
    # The following is already defined and does not need modification
    # However, you may change or add to this code as you see fit, e.g. adding class variables to init

    def __init__(self):
        # Define the string to function command mapping
        self.command_dict = {
            "help" : self.help,
            "init_game" : self.init_game,
            "legal" : self.legal,
            "play" : self.play,
            "genmove" : self.genmove,
            "undo" : self.undo,
            "score" : self.score,
            "winner" : self.winner,
            "show" : self.show,
        }
        
        self.num_rows = None
        self.num_cols = None
        self.handicap = 0.0
        self.score_cutoff = 0.0
        self.board = None
        self.current_player = 1
        self.history = []
        self.game_over = False
        self.winner_id = None
        self.scores = (0.0, 0.0)

    # Convert a raw string to a command and a list of arguments
    def process_command(self, string):
        string = string.lower().strip()
        command = string.split(" ")[0]
        args = [x for x in string.split(" ")[1:] if len(x) > 0]
        if command not in self.command_dict:
            print("? Uknown command.\nType 'help' to list known commands.", file=sys.stderr)
            print("= -1\n")
            return False
        try:
            return self.command_dict[command](args)
        except Exception as e:
            print("Command '" + string + "' failed with exception:", file=sys.stderr)
            print(e, file=sys.stderr)
            print("= -1\n")
            return False
        
    # Will continuously receive and execute commands
    # Commands should return True on success, and False on failure
    # Commands will automatically print '= 1' at the end of execution on success
    def main_loop(self):
        while True:
            string = input()
            if string.split(" ")[0] == "exit":
                print("= 1\n")
                return True
            if self.process_command(string):
                print("= 1\n")

    # List available commands
    def help(self, args):
        for command in self.command_dict:
            if command != "help":
                print(command)
        print("exit")
        return True

    #======================================================================================
    # End of predefined functionality. You will need to implement the following functions.
    # Arguments are given as a list of strings
    # We will only test error handling of the play command
    #======================================================================================

    def init_game(self, args):
        '''
            >> init_game <num_cols> <num_rows> <handicap> <score_cutoff>
            Initializes the game board with the dimension (<num_cols>, <num_rows>).
            Sets the handicap for the second player as <handicap>.
            Sets the winning score as <score_cutoff>.
        '''
        # Validate and parse the input arguments
        result = self._init_in_bound(args)
        if not result:
            return result

        # Extract validated parameters
        w,h,p,s = result
        self.num_cols = w
        self.num_rows = h
        self.handicap = p
        self.score_cutoff = s

        # Create empty board filled with underscores
        self.board = np.full((self.num_rows, self.num_cols), '_', dtype=str)
        
        # Initialize game state
        self.current_player = 1  # Player 1 goes first
        self.history = []  # Track moves for undo functionality
        self.game_over = False
        self.winner_id = None
        self.scores = 0, 0 + self.handicap  # Player 2 starts with handicap

        return True

    def legal(self, args):
        '''
            >> legal <col> <row>
            Checks if the current player can play at position (<col>, <row>) on the board.
        '''
        # Check argument count
        if len(args) != 2:
            print("= -1")
            return False
            
        # Make sure game has been initialized
        if not self._is_initialized():
            return False

        # Can't make moves if game is already over
        if self.game_over:
            print("no")
            return True

        # Parse the coordinates from arguments
        coords = self._convert_args(args)
        if coords is None:
            print("= -1")
            return False
        x, y = coords

        # Check if the move is legal (in bounds and cell is empty)
        legal = self._in_bounds(x, y) and self._cell_empty(x, y)
        print("yes" if legal else "no")
        return True
    
    def play(self, args):
        '''
            >> play <col> <row>
            Places the current player's piece at position (<col>, <row>). Check if the move is legal before playing it.
        '''
        # Check argument count
        if len(args) != 2:
            print("= -1")
            return False
            
        # Make sure game has been initialized
        if not self._is_initialized():
            return False
        
        # Parse coordinates from arguments
        coords = self._convert_args(args)
        if coords is None:
            print("= -1")
            return False
        x, y = coords

        # Check if move is legal (game not over, in bounds, cell empty)
        if self.game_over or not self._in_bounds(x, y) or not self._cell_empty(x, y):
            print("= -1")
            return False

        # Place the piece on the board
        self.board[y][x] = str(self.current_player)
        
        # Record the move for undo functionality
        self.history.append((self.current_player, x, y))
        
        # Switch to the other player
        self._switch_player()
        
        # Recalculate scores and check if game should end
        self.scores = self._update_scores()
        self._game_end_check()

        return True
    
    def genmove(self, args):
        '''
            >> genmove
            Generates and plays a random valid move.
            If no legal moves available or game is over, prints "resign".
            Otherwise prints coordinates "x y" and makes the move.
        '''
        # Make sure game has been initialized
        if not self._is_initialized():
            return False
            
        # Can't make moves if game is already over
        if self.game_over:
            print("resign")
            return True

        # Find all empty cells on the board
        empties = [(x, y) for y in range(self.num_rows) for x in range(self.num_cols) if self.board[y][x] == "_"]
        if not empties:
            print("resign")  # No moves available
            return True

        # Pick a random empty cell
        idx = np.random.randint(0, len(empties))
        x, y = empties[idx]
        print(f"{x} {y}")

        # Make the move (same logic as play command)
        self.board[y][x] = str(self.current_player)
        self.history.append((self.current_player, x, y))
        self._switch_player()
        self.scores = self._update_scores()
        self._game_end_check()

        return True

    def undo(self, args):
        '''
            >> undo
            Undoes the last move.
            Fails with "= -1" if no moves to undo.
            Restores board state, switches player back, and clears game end flags.
        '''
        # Make sure game has been initialized
        if not self._is_initialized():
            return False
            
        # Can't undo if no moves have been made
        if not self.history:
            print("= -1")
            return False
        
        # Get the last move from history
        player, x, y = self.history.pop()
        
        # Switch back to the player who made this move
        self._switch_player()
        
        # Remove the piece from the board
        self.board[y][x] = "_"
        
        # Clear game end flags since we're going back in time
        self.game_over = False
        self.winner_id = None
        
        # Recalculate scores after undoing the move
        self.scores = self._update_scores()
        return True

    def score(self, args):
        '''
            >> score
            Prints the current scores for both players.
            Format: "p1_score p2_score" where p2_score includes handicap.
        '''
        if not self._is_initialized():
            return False

        p1, p2 = self._update_scores()
        self.scores = (p1, p2)
        # Print integers when whole, otherwise floats
        p1_str = str(int(p1)) if p1 == int(p1) else str(p1)
        p2_str = str(int(p2)) if p2 == int(p2) else str(p2)
        print(f"{p1_str} {p2_str}")
        return True

    def winner(self, args):
        '''
            >> winner
            Prints the winner information.
            If cutoff > 0: prints "1" or "2" if that player reached cutoff, else "unknown".
            If cutoff = 0: prints "1" or "2" if board is full and that player has higher score, else "unknown".
        '''
        # Make sure game has been initialized
        if not self._is_initialized():
            return False

        # Get current scores
        p1, p2 = self._update_scores()

        # Check winner based on cutoff rules
        if self.score_cutoff > 0:
            # Game ends when someone reaches the cutoff score
            if p1 >= self.score_cutoff:
                print("1")
                return True
            if p2 >= self.score_cutoff:
                print("2")
                return True
            print("unknown")  # No one has reached cutoff yet
            return True
        else:
            # Game only ends when board is full
            if self._board_full():
                if p1 > p2:
                    print("1")
                elif p2 > p1:
                    print("2")
                else:
                    print("unknown")  # Tie
                return True
            print("unknown")  # Board not full yet
            return True

    def show(self, args):
        '''
            >> show
            Shows the game board.
            Prints each row with symbols separated by single spaces.
            Empty cells shown as "_", player pieces as "1" or "2".
        '''
        if not self._is_initialized():
            return False

        for row in self.board:
            line = " ".join(row)
            print(line)
            
        return True

    def _is_initialized(self):
        '''
        Checks if the game has been properly initialized.
        Returns False if the board hasn't been created yet.
        '''
        if self.board is None:
            print("= -1")
            return False
        return True

    def _in_bounds(self, x, y):
        '''
        Checks if the given coordinates are within the board boundaries.
        Returns True if (x, y) is a valid position, False otherwise.
        '''
        return 0 <= x < self.num_cols and 0 <= y < self.num_rows
        
    def _cell_empty(self, x, y):
        '''
        Checks if the cell at the given coordinates is empty.
        Returns True if the cell contains "_", False otherwise.
        '''
        return self.board[y][x] == "_"

    def _board_full(self):
        '''
        Checks if the board is completely filled with pieces.
        Returns True if no empty cells remain, False otherwise.
        '''
        return not np.any(self.board == "_")

    def _game_end_check(self):
        '''
        Checks if the game should end based on current scores and cutoff rules.
        If cutoff > 0: game ends when any player reaches/surpasses cutoff.
        If cutoff = 0: game ends when board is full (highest score wins).
        Updates game_over and winner_id flags accordingly.
        '''
        if self.game_over:
            return True
        
        p1, p2 = self.scores

        if self.score_cutoff > 0:
            if p1 >= self.score_cutoff:
                self.game_over = True
                self.winner_id = 1
            elif p2 >= self.score_cutoff:
                self.game_over = True
                self.winner_id = 2
        else:
            if self._board_full():
                self.game_over = True
                if p1 > p2:
                    self.winner_id = 1
                elif p2 > p1:
                    self.winner_id = 2

    def _update_scores(self):
        '''
        Recalculates scores for both players based on current board state.
        Implements PoE2 scoring rules: maximal runs of length L contribute 2^(L-1) points.
        Stones not in any run of length >= 2 contribute 1 point each.
        Player 2's score includes the handicap.
        Returns (score1, score2) tuple.
        '''
        # Initialize scores and tracking arrays
        p1, p2 = 0,0
        covered1 = np.zeros((self.num_rows, self.num_cols), dtype=bool)  # Track stones in runs for player 1
        covered2 = np.zeros((self.num_rows, self.num_cols), dtype=bool)  # Track stones in runs for player 2
        
        # Check all four directions: horizontal, vertical, diagonal, anti-diagonal
        directions = [(1, 0), (0, 1), (1, 1), (1, -1)]

        for dx, dy in directions:
            for y in range(self.num_rows):
                for x in range(self.num_cols):
                    p = self.board[y][x]
                    if p == "_":  # Skip empty cells
                        continue
                    
                    # Check if this is the start of a run (previous cell in direction is different)
                    px, py = x - dx, y - dy
                    if 0 <= px < self.num_cols and 0 <= py < self.num_rows and self.board[py][px] == p:
                        continue  # Not a start, skip
                    
                    # Measure the length of this run
                    length = 0
                    xx, yy = x, y
                    while 0 <= xx < self.num_cols and 0 <= yy < self.num_rows and self.board[yy][xx] == p:
                        length += 1
                        xx += dx
                        yy += dy
                    
                    # Only runs of length 2 or more contribute points
                    if length >= 2:
                        add = 2 ** (length - 1)  # PoE2 scoring formula
                        # Add points to the appropriate player and mark stones as covered
                        if p == "1":
                            p1 += add
                            for i in range(length):
                                covered1[y + i * dy][x + i * dx] = True
                        else:
                            p2 += add
                            for i in range(length):
                                covered2[y + i * dy][x + i * dx] = True

        # Add 1 point for each stone not in any run of length >= 2
        for y in range(self.num_rows):
            for x in range(self.num_cols):
                p = self.board[y][x]
                if p == "1" and not covered1[y][x]:
                    p1 += 1  # Single stone = 1 point
                elif p == "2" and not covered2[y][x]:
                    p2 += 1  # Single stone = 1 point

        # Add handicap to player 2's score
        p2 += self.handicap
        return (p1, p2)

    def _convert_args(self, args):
        '''
        Converts the first two command arguments to integers.
        Returns (x, y) coordinates or None if the conversion fails.
        '''
        try:
            return int(args[0]), int(args[1])
        except (ValueError, IndexError):
            return None

    def _switch_player(self):
        '''
        Switches the current player from 1 to 2 or from 2 to 1.
        '''
        self.current_player = 2 if self.current_player == 1 else 1

    def _init_in_bound(self, args):
        '''
        >> _init_in_bound <num_cols> <num_rows> <handicap> <score_cutoff>
        Checks if the width (w) and height (h) are within the acceptable bounds (1-20)
        Checks if the handicap is a real number (p)
        Checks if the score_cutoff (s) is 0, returning NULL to represent infinite
        '''
        # Check argument count
        if len(args) != 4:
            print("= -1")
            return False
            
        # Try to convert string arguments to numbers
        try:
            w = int(args[0])  # width
            h = int(args[1])  # height
            p = float(args[2])  # handicap
            s = float(args[3])  # score cutoff
        except ValueError:
            print("= -1")
            return False

        # Check if parameters are within valid ranges (width/height 1-20, handicap/cutoff >= 0)
        if (w > 20 or w < 1) or (h > 20 or h < 1) or (p < 0) or (s < 0):
            print('= -1')
            return False
        
        return w,h,p,s

    #======================================================================================
    # End of functions requiring implementation
    #======================================================================================

if __name__ == "__main__":
    interface = CommandInterface()
    interface.main_loop()