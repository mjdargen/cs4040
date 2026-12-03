import pgzrun
from pgzero.builtins import *

# tile map scale
MAP_SCALE = 2

# load level 1 here only to know how big to make the window
# (start() loads the real level, and the layers, with load_level())
level = load_tile_map("pl1.tmx", scale=MAP_SCALE)

# Pygame Constants - compute with level dimensions
WIDTH = level.cols * level.tile_width
HEIGHT = level.rows * level.tile_height
TITLE = "Platformer Levels"

# define Sprites
fox_idle = Sprite("fox", frame_width=24, frame_height=16, row=1, frames=14, fps=2)
fox_walk = Sprite("fox", frame_width=24, frame_height=16, row=2, frames=8, fps=10)

# define the Actor
fox = Actor(fox_idle)

# global variables
gravity = 1


# runs once at beginning before draw()/update(), and again on every restart
def start():
    fox.scale = 2.5
    fox.velocity_x = 5
    fox.jump_velocity = -16
    game.lives = 3
    # loads the appropriate level at start / restart
    load_level()


# loads the map for game.level and puts the fox at its starting spot
# used to start the game, to go to the next level, and to try a level again
def load_level():
    global level, platforms, hazards, collectables
    # each level has its own map and starting spot
    if game.level == 1:
        level = load_tile_map("pl1.tmx", scale=MAP_SCALE)
        fox.bottomleft = (0, HEIGHT - 40)
    elif game.level == 2:
        level = load_tile_map("pl2.tmx", scale=MAP_SCALE)
        fox.bottomleft = (0, HEIGHT - 40)
    # make every level have the same layers
    # leaving layers blank on some levels is totally fine!
    platforms = level["platforms"]
    hazards = level["hazards"]
    collectables = level["collectables"]
    # the fox starts the level alive and standing still
    fox.alive = True
    fox.on_ground = False
    fox.velocity_y = 0


# displays the new frame
def draw():
    screen.clear()  # clears the screen
    screen.fill("lightslateblue")  # fills background color
    # draw every layer of the tile map, in the order Tiled shows them
    level.draw()
    # draw the fox if still alive
    if fox.alive:
        fox.draw()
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

    # handle left movement
    if keyboard.LEFT and fox.left > 0:
        fox.x -= fox.velocity_x
        # flip image and change sprite
        fox.sprite = fox_walk
        fox.flip_h = True
        # if the movement caused a collision
        collision_index = fox.collidelist(platforms)
        if collision_index != -1:
            # get object that fox collided with
            collided_platform = platforms[collision_index]
            # use it to calculate position where there is no collision
            fox.left = collided_platform.right

    # handle right movement
    elif keyboard.RIGHT and fox.right < WIDTH:
        fox.x += fox.velocity_x
        # flip image and change sprite
        fox.sprite = fox_walk
        fox.flip_h = False
        # if the movement caused a collision
        collision_index = fox.collidelist(platforms)
        if collision_index != -1:
            # get object that fox collided with
            collided_platform = platforms[collision_index]
            # use it to calculate position where there is no collision
            fox.right = collided_platform.left
    # otherwise idle
    else:
        fox.sprite = fox_idle

    # assume not on the ground unless a collision proves otherwise
    fox.on_ground = False
    # apply gravity
    fox.velocity_y += gravity
    # move vertically
    fox.y += fox.velocity_y
    # check for platform collision
    collision_index = fox.collidelist(platforms)
    if collision_index != -1:
        # get the platform that caused the collision
        collided_platform = platforms[collision_index]
        # falling down - landed on top of a platform
        if fox.velocity_y > 0:
            fox.bottom = collided_platform.top
            fox.on_ground = True
        # moving up - bumped head on bottom of a platform
        elif fox.velocity_y < 0:
            fox.top = collided_platform.bottom
        # stop vertical movement after hitting something
        fox.velocity_y = 0

    # fox collided with hazard: lose a life and try this level again
    if fox.collidelist(hazards) != -1:
        game.lives -= 1
        if game.lives > 0:
            load_level()
        # out of lives: game over, and restart from level 1 after 3 seconds
        else:
            fox.alive = False
            game.lose(3)

    # check if fox collected collectables
    mushroom_index = fox.collidelist(collectables)
    if mushroom_index != -1:
        collectables.pop(mushroom_index)

    # collected everything: win after the last level, otherwise go to the next one
    if len(collectables) == 0:
        if game.level == 2:
            game.win()
        else:
            game.level += 1
            load_level()


# keyboard pressed event listener
def on_key_down(key):
    # up key and on the ground
    if key == keys.UP and fox.on_ground:
        fox.velocity_y = fox.jump_velocity


pgzrun.go()
