import { Group, Pagination, Select, Text } from "@mantine/core";
import { TABLE_PAGE_SIZES, pageCount, pageRange } from "../pagination";

export function TablePagination({
  totalItems,
  page,
  pageSize,
  onPageChange,
  onPageSizeChange,
}: {
  totalItems: number;
  page: number;
  pageSize: number;
  onPageChange: (page: number) => void;
  onPageSizeChange: (pageSize: number) => void;
}) {
  const totalPages = pageCount(totalItems, pageSize);
  const range = pageRange(totalItems, page, pageSize);

  return (
    <Group justify="space-between" align="center" gap="sm" mt="md" wrap="wrap">
      <Text size="sm" c="dimmed">
        {range.start.toLocaleString()}–{range.end.toLocaleString()} of{" "}
        {totalItems.toLocaleString()}
      </Text>
      <Group gap="sm" wrap="nowrap">
        <Select
          aria-label="Rows per page"
          data={TABLE_PAGE_SIZES.map((size) => ({
            value: String(size),
            label: `${size} rows`,
          }))}
          value={String(pageSize)}
          onChange={(value) => {
            if (value) onPageSizeChange(Number(value));
          }}
          allowDeselect={false}
          w={112}
          size="xs"
        />
        <Pagination
          value={page}
          total={totalPages}
          onChange={onPageChange}
          size="sm"
          withEdges={totalPages > 5}
        />
      </Group>
    </Group>
  );
}
