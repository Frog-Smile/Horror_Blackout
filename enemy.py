from billboard import Billboard
from animate_sprite import AnimatedSprite


class Enemy(Billboard):

    ANIMATIONS = {
        "idle": 0,
        "walk": 1,
        "run": 2,
        "attack": 3
    }

    def __init__(self, x, y):
        self.animation = AnimatedSprite(
            "graphics/enemy.png"
        )

        super().__init__(
            x,
            y,
            image_path=None,
            height=1.0,
            altitude=0.2,
            image=self.animation.get_image()
        )

        self.state = "idle"
        self.set_state("run")
        self.size = 3

    def set_state(self, state):
        if state not in self.ANIMATIONS:
            return

        if state != self.state:
            self.state = state
            self.animation.set_animation(self.ANIMATIONS[state])

    def update(self, dt):
        self.animation.update(dt)

        self.image = self.animation.get_image()

        self.width = (
            self.height *
            self.image.get_width() /
            self.image.get_height()
        )


from billboard import Billboard
from animate_sprite import AnimatedSprite


class Enemy(Billboard):

    ANIMATIONS = {
        "idle": 0,
        "walk": 1,
        "run": 2,
        "attack": 3
    }

    def __init__(self, x, y):
        self.animation = AnimatedSprite(
            "graphics/enemy.png"
        )

        super().__init__(
            x,
            y,
            image_path=None,
            height=1.0,
            altitude=0.2,
            image=self.animation.get_image()
        )

        self.state = "idle"
        self.set_state("run")
        self.size = 3

    def set_state(self, state):
        if state not in self.ANIMATIONS:
            return

        if state != self.state:
            self.state = state
            self.animation.set_animation(self.ANIMATIONS[state])

    def update(self, dt):
        self.animation.update(dt)

        self.image = self.animation.get_image()

        self.width = (
            self.height *
            self.image.get_width() /
            self.image.get_height()
        )
