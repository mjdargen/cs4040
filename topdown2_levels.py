import pgzrun
from pgzero.builtins import *

# tile map scale
MAP_SCALE = 2

# load level 1 here only to know how big to make the window
# (start() loads the real level, and the layers, with load_level())
level = load_tile_map("tl1.tmx", scale=MAP_SCALE)

# Pygame Constants - compute with level dimensions
WIDTH = level.cols * level.tile_width
HEIGHT = level.rows * level.tile_height
TITLE = "Top-Down Levels"

# define Sprites
idle = Sprite("rabbit", frame_width=16, frame_height=16, row=0, frames=2, fps=3)
walk_down = Sprite("rabbit", frame_width=16, frame_height=16, row=4, frames=2, fps=10)
walk_up = Sprite("rabbit", frame_width=16, frame_height=16, row=5, frames=2, fps=10)
walk_left = Sprite("rabbit", frame_width=16, frame_height=16, row=6, frames=2, fps=10)
walk_right = Sprite("rabbit", frame_width=16, frame_height=16, row=7, frames=2, fps=10)

# define the Actor
rabbit = Actor(idle)


# runs once at beginning before draw()/update(), and again on every restart
def start():
    rabbit.scale = MAP_SCALE
    rabbit.velocity = 4
    game.lives = 3
    # loads the appropriate level at start / restart
    load_level()


# loads the map for game.level and puts the rabbit at its starting spot
# used to start the game, to go to the next level, and to try a level again
def load_level():
    global level, ground, walls, hazards, collectables
    # each level has its own map and starting spot (a column and row from Tiled)
    if game.level == 1:
        level = load_tile_map("tl1.tmx", scale=MAP_SCALE)
        rabbit.pos = level.map_to_pos(6, 10)
    elif game.level == 2:
        level = load_tile_map("tl2.tmx", scale=MAP_SCALE)
        # the left edge, in the same row as the exit on the right side of level 1
        rabbit.pos = level.map_to_pos(1, 10)
    # make every level have the same layers
    # leaving layers blank on some levels is totally fine!
    ground = level["ground"]
    walls = level["walls"]
    hazards = level["hazards"]
    collectables = level["collectables"]
    # the rabbit starts the level alive and standing still
    rabbit.alive = True
    rabbit.sprite = idle


# displays the new frame
def draw():
    screen.clear()  # clears the screen
    # draw every layer of the tile map, in the order Tiled shows them
    level.draw()
    # draw the rabbit if still alive
    if rabbit.alive:
        rabbit.draw()
    screen.draw.text(f"Level: {game.level}", topleft=(10, 10))
    screen.draw.text(f"Lives: {game.lives}", topright=(WIDTH - 10, 10))

    # draw messages over top
    if game.state == "lost":
        screen.draw.text("Game Over", center=(WIDTH / 2, HEIGHT / 2))
    elif game.state == "won":
        screen.draw.text("You win!", center=(WIDTH / 2, HEIGHT / 2))


# updates game state between drawing of each frame
def update():
    # if game state is not playing, just return
    if game.state != "playing":
        return

    # handle rabbit left movement
    if keyboard.LEFT:
        # change x position and sprite
        rabbit.x -= rabbit.velocity
        rabbit.sprite = walk_left
        # if the movement caused a collision
        collision_index = rabbit.collidelist(walls)
        if collision_index != -1:
            # get object that rabbit collided with
            collided_wall = walls[collision_index]
            # use it to calculate position where there is no collision
            rabbit.left = collided_wall.right

    # handle rabbit right movement
    elif keyboard.RIGHT:
        # change x position and sprite
        rabbit.x += rabbit.velocity
        rabbit.sprite = walk_right
        # if the movement caused a collision
        collision_index = rabbit.collidelist(walls)
        if collision_index != -1:
            # get object that rabbit collided with
            collided_wall = walls[collision_index]
            # use it to calculate position where there is no collision
            rabbit.right = collided_wall.left

    # handle rabbit up movement
    elif keyboard.UP:
        # change y position and sprite
        rabbit.y -= rabbit.velocity
        rabbit.sprite = walk_up
        # if the movement caused a collision
        collision_index = rabbit.collidelist(walls)
        if collision_index != -1:
            # get object that rabbit collided with
            collided_wall = walls[collision_index]
            # use it to calculate position where there is no collision
            rabbit.top = collided_wall.bottom

    # handle rabbit down movement
    elif keyboard.DOWN:
        # change y position and sprite
        rabbit.y += rabbit.velocity
        rabbit.sprite = walk_down
        # if the movement caused a collision
        collision_index = rabbit.collidelist(walls)
        if collision_index != -1:
            # get object that rabbit collided with
            collided_wall = walls[collision_index]
            # use it to calculate position where there is no collision
            rabbit.bottom = collided_wall.top

    # otherwise idle
    else:
        rabbit.sprite = idle

    # rabbit collided with hazard: lose a life and try this level again
    if rabbit.collidelist(hazards) != -1:
        game.lives -= 1
        if game.lives > 0:
            load_level()
        # out of lives: game over, and restart from level 1 after 3 seconds
        else:
            rabbit.alive = False
            game.lose(3)

    # check if rabbit collected collectables
    heart_index = rabbit.collidelist(collectables)
    if heart_index != -1:
        collectables.pop(heart_index)

    # collected everything: win after the last level, otherwise go to the next one
    if len(collectables) == 0:
        if game.level == 2:
            game.win()
            rabbit.sprite = idle  # stop the walking animation, since update() stops
        # on the other levels, walk off the screen to get to the next one
        elif rabbit.left < 0 or rabbit.right > WIDTH or rabbit.top < 0 or rabbit.bottom > HEIGHT:
            game.level += 1
            load_level()


pgzrun.go()
