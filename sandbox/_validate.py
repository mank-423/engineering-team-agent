import app


def main():
    demo = app.demo
    assert demo is not None
    print(type(demo).__name__)
    print('blocks_ok')


if __name__ == '__main__':
    main()
