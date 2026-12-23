import React, { useState } from 'react';
import { useCachedImage, hasImageInMemory } from '@/utils/imageStore';

const MenuItemImage = ({ src, alt }) => {
  const url = useCachedImage(src);
  const [shown, setShown] = useState(() => hasImageInMemory(src));

  return (
    <div className="w-full h-full bg-muted">
      {url && (
        <img
          src={url}
          alt={alt}
          decoding="async"
          onLoad={() => setShown(true)}
          className={`w-full h-full object-cover transition-opacity duration-300 ${shown ? 'opacity-100' : 'opacity-0'}`}
        />
      )}
    </div>
  );
};

export default MenuItemImage;
