if input('go?'):
    try:
        print('mounting...')
        uos.mount(vfs, '/sd', readonly=False)
    except OSError:
        print('mount failed, making filesystem...')
        uos.VfsFat.mkfs(sd)
        print('mounting...')
        uos.mount(vfs, '/sd', readonly=False)

    # Create a file and write something to it
    with open('/sd/data.txt', 'a') as file:
        print('Writing to data.txt...')
        file.write('Welcome to microcontrollerslab!\r\n')
        file.write('This is a test\r\n')

    # Open the file we just created and read from it
    with open('/sd/data.txt', 'r') as file:
        print('Reading data.txt...')
        data = file.read()
        print(data)
