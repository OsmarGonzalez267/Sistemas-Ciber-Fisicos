
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState


class RuedasMoMa(Node):

    def __init__(self):
        super().__init__('moma_ruedas_tf')

        self.publisher = self.create_publisher(
            JointState,
            '/joint_states',
            10
        )

        self.timer = self.create_timer(
            0.1,
            self.publicar_ruedas
        )

        self.get_logger().info(
            'Publicando posiciones de las 4 ruedas en 0 rad'
        )

    def publicar_ruedas(self):

        msg = JointState()

        msg.header.stamp = self.get_clock().now().to_msg()

        msg.name = [
            'wheel_fl_joint',
            'wheel_fr_joint',
            'wheel_rl_joint',
            'wheel_rr_joint'
        ]

        msg.position = [
            0.0,
            0.0,
            0.0,
            0.0
        ]

        self.publisher.publish(msg)


def main():

    rclpy.init()

    node = RuedasMoMa()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
