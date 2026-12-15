// Temporary Metro entry in the isolated test copy. Never fall back to bundled video.
import React from 'react';
import { Clipboard } from 'react-native';
import { registerRootComponent } from 'expo';
import App from '../../src/App';
import { lineup } from '../../src/fixtures';

function StoragePlayer() {
  const [ready, setReady] = React.useState(false);
  React.useEffect(() => {
    // The pinned TV player only declares a launcher activity. Read the
    // synthetic identifier once in the foreground, including for the denial test.
    let active = true;
    const read = async attempts => {
      const text = await Clipboard.getString();
      if (!active) return;
      if (text?.startsWith('tdc-fixture:content://')) {
        Clipboard.setString('');
        lineup[0].video = { uri: text.slice('tdc-fixture:'.length), useCaching: false };
        setReady(true);
      } else if (attempts > 0) {
        setTimeout(() => read(attempts - 1), 250);
      }
    };
    read(12);
    return () => { active = false; };
  }, []);
  return ready ? React.createElement(App) : null;
}
registerRootComponent(StoragePlayer);
