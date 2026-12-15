import Image from "next/image";

export default function DefaultAvatar({
  size,
  className = "rounded-full",
}: {
  size: number;
  className?: string;
}) {
  return (
    <Image
      src="/default-avatar.png"
      alt=""
      width={size}
      height={size}
      className={`shrink-0 object-cover ${className}`}
      unoptimized
    />
  );
}
