import copy

import pygame, math
#Coordinates are top-left based
#Inputs will be dicts in the {character: direction} format
#Hopefully it works
def sine(n: float | int) -> float | int:
    return math.sin(math.radians(n))

def cosine(n: float | int) -> float | int:
    return math.cos(math.radians(n))

class Platform:
    def __init__(self, x, y, width, height, passable):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.passable = passable

class Ground(Platform):
    pass

class Archetype:
    def __init__(self, name, moveset, dash_spd, dash_duration, intangibility_frames):
        self.name = name
        self.moveset = moveset
        self.dash_spd = dash_spd
        self.dash_duration = dash_duration
        self.intangibility_frames = intangibility_frames

class Character:
    def __init__(self, archetype, name, colour, heavies, x, y, width, height, gravity, ground_acceleration, air_acceleration, grounded_max_move_speed, air_max_move_speed, jump_force, max_air_jumps, jump_delay, dash_delay):
        self.player = None #Temp
        self.archetype = archetype
        self.name = name
        self._colour = colour
        self.moveset = self.archetype.moveset | heavies #Non-overlapping dictionaries
        self.x = x
        self.y = y
        self.grounded = False
        self.percent = 0
        self.lives = 3 #Default
        self.intangible = False
        self.is_respawning = False
        self.respawn_pos = None
        self.in_hitstun = False
        self.hitstun_timer = 0

        self.width = width
        self.height = height

        self.facing = "right"

        self.hurtboxes = self.create_hurtboxes()

        self.vx = 0
        self.vy = 0

        self.gravity = gravity
        self.ground_acceleration = ground_acceleration
        self.air_acceleration = air_acceleration
        self.grounded_max_move_speed = grounded_max_move_speed
        self.air_max_move_speed = air_max_move_speed
        self.jump_force = jump_force
        self.max_air_jumps = max_air_jumps
        self.air_jumps_used = 0
        self.jump_delay = jump_delay #Measured in ticks
        self.dash_delay = self.base_dash_delay = dash_delay
        self.time_since_last_jump = float("inf") #Measured in ticks
        self.time_since_last_dash = float("inf") #Also measured in ticks
        self.time_on_ground = 0
        self.can_jump = True

        self.is_dashing = False

        # Property must change when adding animation
        # Modification in the movement zone
        self.current_animation = None

    def set_player(self, player):
        self.player = player

    def set_colour(self, colour):
        self._colour = colour

    def get_colour(self):
        return self._colour

    def reset_character_lives(self):
        self.lives = 3
        self.is_respawning = False

    def update_facing(self):
        if self.vx < 0:
            self.facing = "left"
        elif self.vx > 0:
            self.facing = "right"
        else:
            pass

    def update_moveset(self, updated_moveset):
        #Where applicable (Brawlhalla...)
        self.moveset = updated_moveset

    def jump(self):
        if self.air_jumps_used < self.max_air_jumps and self.time_since_last_jump >= self.jump_delay:
            self.vy = -self.jump_force

            if not self.grounded:
                self.air_jumps_used += 1

            self.grounded = False
            self.time_since_last_jump = 0

            self.can_jump = False

    def dash(self, directions):
        if self.time_since_last_dash < self.dash_delay:
            return

        self.is_dashing = True
        self.dash_timer = self.archetype.dash_duration
        self.intangible = False

        if self.time_since_last_dash >= self.dash_delay:
            if self.grounded:
                if "left" in directions and self.facing == "left":
                    self.vx -= self.archetype.dash_spd
                elif "right" in directions and self.facing != "left":
                    self.vx += self.archetype.dash_spd
                elif "left" in directions:
                    self.vx -= self.archetype.dash_spd
                else:
                    self.intangible = True
            else:
                if "left" in directions and self.facing == "left":
                    self.vx -= self.archetype.dash_spd
                elif "right" in directions:
                    self.vx += self.archetype.dash_spd
                elif "left" in directions  and self.facing != "left":
                    self.vx -= self.archetype.dash_spd
                elif "up" in directions:
                    self.vy -= self.archetype.dash_spd
                elif "down" in directions:
                    self.vy += self.archetype.dash_spd
                else:
                    self.vx = self.vy = 0
                self.intangible = True

            self.time_since_last_dash = 0


    def apply_gravity(self):
        if not self.grounded:
            self.vy += self.gravity
        else:
            self.vy = 0

    def move(self, directions):
        accel = self.air_acceleration
        max_speed = self.air_max_move_speed

        if self.grounded:
            accel = self.ground_acceleration
            max_speed = self.grounded_max_move_speed

        if 'up' in directions:
            if self.can_jump:
                self.update_facing()
                self.jump()
        else:
            self.can_jump = True

        if 'down' in directions:
            if self.time_on_ground >= 10:
                self.vy += self.gravity
                self.grounded = False
                self.time_on_ground = 0
            elif not self.grounded:
                self.vy += self.air_acceleration

        # Target = Horizontal Direction
        target = 0
        if 'left' in directions:
            target -= 1
        if 'right' in directions:
            target += 1

        if target != 0:
            self.vx += target * accel
        else:
            self.vx *= 0.8

        if self.vx > max_speed:
            self.vx = max_speed
        if self.vx < -max_speed:
            self.vx = -max_speed

        if self.grounded:
            self.update_facing()

    def attack(self, inputs):
        if "attack" in inputs:
            if self.grounded:
                if "down" in inputs:
                    return self.moveset["dLight"]
                elif self.facing in inputs:
                    return self.moveset["fLight"]
                else:
                    return self.moveset["nLight"]
            else:
                if "down" in inputs:
                    return self.moveset["dAir"]
                elif self.facing in inputs:
                    return self.moveset["fAir"]
                elif "up" in inputs:
                    return self.moveset["uAir"]
                else:
                    return self.moveset["nLight"]
        elif "heavy" in inputs:
            if self.grounded:
                pass
                #We have no heavies yet
            else:
                if "up" in inputs:
                    pass
                    #Add a recovery move
                elif "down" in inputs:
                    pass
                    #Add a ground pound
        return None

    def execute(self, move_name):
        #TODO: We want the character to be able to create an Attack Object onto the game which can be interacted with
        #TODO: This should also make the character inputs be disabled for the length of the attack so the character cannot move while attacking
        #TODO: Should return the Attack object in question, so the Game Class can figure out which hitboxes are active
        try:
            attack_output = copy.deepcopy(self.moveset[move_name])
            #Should allow the attacks to have their own "identities" so do not reuse the same attack instance?
            #Inv. this
            attack_output.assign_owner(self)
            return attack_output
        except KeyError:
            pass

    def create_hurtboxes(self):
        return pygame.Rect([self.x, self.y, self.width, self.height])

    def get_hit(self, hitbox): # Add SDI later
        print(f"Player {self.name} got hit!")
        self.percent += hitbox.damage
        #Damage formulas to be WIP based on testing
        multiplier = 1 if hitbox.fixed_force else self.percent / 10

        self.vx = hitbox.force * cosine(hitbox.direction) * multiplier
        self.vy = hitbox.force * sine(hitbox.direction) * multiplier

        self.in_hitstun = True
        self.hitstun_timer = hitbox.hitstun

    def is_alive(self):
        return self.lives > 0

class Attack:
    def __init__(self, associated_hitboxes, length, owner=None):
        #TODO: Kill the Attack if it is ownerless when it comes out
        self.associated_hitboxes = associated_hitboxes
        self.active_ticks = 0
        self.current_hitboxes = [hitbox for hitbox in self.associated_hitboxes if self.active_ticks in hitbox.active_frames]
        self.length = length
        self.owner = owner
        self.obsolete = False

    def update(self):
        self.active_ticks += 1
        if any(any(frames >= self.active_ticks for frames in hitbox.active_frames) for hitbox in self.associated_hitboxes):
            self.current_hitboxes = [hitbox for hitbox in self.associated_hitboxes if self.active_ticks in hitbox.active_frames]
        if self.length >= self.active_ticks:
            self.obsolete = True

    def collide(self, characters):
        colliding_hitboxes = []
        for character in characters:
            if character == self.owner:
                continue
            if character.intangible:
                continue

            else:
                hitboxes = sorted(self.current_hitboxes, key=lambda hb: -hb.priority)
                for hitbox in hitboxes:
                    if hitbox.collide(character):
                        colliding_hitboxes.append(hitbox)

                if colliding_hitboxes:
                    return colliding_hitboxes  # So we can apply knockback of specific hitbox
        return None

    def assign_owner(self, owner):
        self.owner = owner

class Hitbox:
    def __init__(self, x, y, width, height, active_frames, damage, force, direction, facing, hitstun, priority=0, fixed_force=False):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.active_frames = active_frames #e.g. if attack is inputted, maybe this specific hitbox is active on frames 8 to 9, and appears as (8, 9)
        self.damage = damage
        self.force = force
        self.direction = direction #degrees
        self.facing = facing
        self.hitstun = hitstun
        self.priority = priority
        self.fixed_force = fixed_force
        self.rect = None

    def make_rect(self, owner):
        if owner.facing == "right":
            self.x += owner.x
            self.y += owner.y
        else:
            self.x -= owner.x + owner.width
            self.y -= owner.y
        self.rect = pygame.Rect([self.x, self.y, self.width, self.height])

    def collide(self, characters, owner):
        for character in characters:
            if character == owner:
                continue
            self.make_rect(owner)
            if self.rect.colliderect(character.hurtboxes):
                return self
        return None

class Projectile(Hitbox):
    #Moving static (unchanging) hitbox
    def __init__(self, x, y, width, height, active_frames, damage, force, direction, facing, hitstun, movement_function, time_alive):
        super().__init__(x, y, width, height, active_frames, damage, force, direction, facing, hitstun)
        self.movement_function = movement_function
        self.time_alive = time_alive

    def move(self):
        self.x, self.y = self.movement_function(self)

